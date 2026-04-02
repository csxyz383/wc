import os
import re
import math
import requests
import logging
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import helper_fn
import web_shell
import json
import threading
import postgres_db


connection=None

def init_db():
    global connection
    connection=postgres_db.create_connection('','','')
    if connection is None:
        print('unable to connect to db')
        exit(0)


SUSPICIOUS_KEYWORDS = [
    r"eval\(", r"base64_decode\(", r"system\(", r"shell_exec\(",
    r"passthru\(", r"exec\(", r"popen\(", r"assert\(",
    r"Request\.Item", r"WScript\.Shell"
]

class NewFileHandler(FileSystemEventHandler):
    def on_created(self, event):
        """Called when a file or directory is created."""
        if not event.is_directory:
            print(f"New file detected: {event.src_path}")
            # Add your file processing logic here
            logging.info(f"New file detected: {event.src_path}")
            url = get_url_from_metadata(event.src_path)
            scan_file_for_webshell(event.src_path, url)

def file_observer():
    directory_to_watch = "data/web_data"  # Monitor the current directory
    event_handler = NewFileHandler()
    observer = Observer()
    observer.schedule(event_handler, path=directory_to_watch, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


def calculate_entropy(data):
    if not data:
        return 0
    entropy = 0
    for x in range(256):
        p_x = float(data.count(chr(x))) / len(data)
        if p_x > 0:
            entropy += - p_x * math.log(p_x, 2)
    return entropy

def scan_file_for_webshell(filepath,url):
    logging.info(f"recieved file {filepath} for scanning")
    try:
        with open(filepath, 'r', errors='ignore') as f:
            content = f.read()

        #criticality : high
        '''web_extensions = ['.php', '.asp', '.aspx', '.jsp', '.py']
        soup = BeautifulSoup(content, "html.parser")
        links = soup.find_all("a")
        for link in links:
            href = link.get("href")
            if href:
                #full_url=urljoin(base_url, href)
                for ext in web_extensions:
                    if re.search(ext,href,re.IGNORECASE):
                        logging.info(f"[!] Suspicious link '{href}' found in {filepath}")
                        store_in_high_criticality_file(content)
                        return'''
        if web_shell.scan_url_for_webshells(url):
            #logging.info(f"[!] Suspicious URL '{url}' found in {filepath}")
            store_in_high_criticality_file(content)
            #update_metadata(url,filepath,3)
            postgres_db.update_criticality(connection, Path(filepath).name, 3)
            return


        #criticality : medium
        '''for keyword in SUSPICIOUS_KEYWORDS:
            if re.search(keyword, content, re.IGNORECASE):
                logging.info(f"[!] Suspicious keyword '{keyword}' found in {filepath}")
                store_in_medium_criticality_file(content)
                return '''
        if web_shell.scan_file_for_webshell_content(content)==1:
            #logging.info(f"[!] Suspicious content '{content}' found in {filepath}")
            store_in_medium_criticality_file(content)
            #update_metadata(url,filepath,2)
            postgres_db.update_criticality(connection, Path(filepath).name, 2)
            return
        
        #criticality : low
        '''
        entropy = calculate_entropy(content)
        if entropy > 5.0:
            logging.info(f"[!] High entropy ({entropy:.2f}) detected in {filepath} - possible obfuscation")
            store_in_low_criticality_file(content)
            return '''
        if web_shell.scan_file_for_webshell_content(content)==2:
            #logging.info(f"[!] Suspicious content '{content}' found in {filepath}")
            store_in_low_criticality_file(content)
            #update_metadata(url,filepath,1)
            postgres_db.update_criticality(connection, Path(filepath).name, 1)
            return

        #Normal webdata : No criticality
        #logging.info("storing file at normal path")
        store_in_normal_path(content)
        #update_metadata(url,filepath,0)
        postgres_db.update_criticality(connection, Path(filepath).name, 0)

            
    except Exception as e:
        logging.info(f"Error reading {filepath}: {e}")

def update_metadata(url,filepath,criticality):
    helper_fn.lock2.acquire()
    try:
        with open('metadata/data.json','r') as f:
            content=f.read()
        data=json.loads(content)
        file_name = Path(filepath).name
        for item in data.get('data', []):
            if item.get('path')==file_name:
                item['criticality']=criticality
                break
        with open('metadata/data.json','w') as f:
            json.dump(data,f,indent=4)
    except Exception as e:
        logging.error(f"Error updating metadata: {e}")
    finally:
        helper_fn.lock2.release()

i_l=0
i_m=0
i_h=0
i_n=0

def store_in_normal_path(content):
    global i_n
    with open(f"data/normal_web_data/data_{i_n}.txt", "w") as f:
        f.write(content)
    i_n+=1

def store_in_high_criticality_file(content):
    global i_h
    with open(f"data/high_criticality_data/data_{i_h}.txt", "w") as f:
        f.write(content)
    i_h+=1

def store_in_medium_criticality_file(content):
    global i_m
    with open(f"data/medium_criticality_data/data_{i_m}.txt", "w") as f:
        f.write(content)
    i_m+=1

def store_in_low_criticality_file(content):
    global i_l
    with open(f"data/low_criticality_data/data_{i_l}.txt", "w") as f:
        f.write(content)
    i_l+=1


def scan_webshell_folder():
    os.makedirs("data/high_criticality_data", exist_ok=True)
    os.makedirs("data/medium_criticality_data", exist_ok=True)
    os.makedirs("data/low_criticality_data", exist_ok=True)
    os.makedirs("data/normal_web_data",exist_ok=True)
    logging.basicConfig(filename="log_analyser.log", level=logging.INFO,format='%(asctime)s - %(levelname)s - %(message)s')

    logging.info("Log analyser started")
    folder_path = Path('./data/web_data')
    files_to_read = folder_path.glob('*.txt')
    for file_path in files_to_read:
        if file_path.is_file():
            url=get_url_from_metadata(file_path)
            logging.info(f"Scanning {file_path} and url :{url} for webshell criticality")
            scan_file_for_webshell(file_path,url)
    

def get_url_from_metadata(file_path):
    helper_fn.lock2.acquire()
    try:
        with open('metadata/data.json','r') as f:
            content=f.read()
        data=json.loads(content)
        file_name = Path(file_path).name
        for item in data.get('data', []):
            if item.get('path')==file_name:
                return item.get('url')
    except Exception as e:
        logging.error(f"Error reading metadata: {e}")
    finally:
        helper_fn.lock2.release()
    return None

if __name__ == "__main__":

    init_db()

    threading.Thread(target=scan_webshell_folder).start()
    threading.Thread(target=file_observer).start()

