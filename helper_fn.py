import queue
import json
import requests
from bs4 import BeautifulSoup
import socket
from urllib.parse import urljoin
import threading
import logging
import time
import web_shell
import bloom_filter_check
import postgres_db



lock1=threading.Lock()
lock2=threading.Lock()

connection=None

def init_db():
    connection=postgres_db.create_connection('','','')
    if connection is None:
        print('unable to connect to db')
        exit(0)
    postgres_db.create_table(connection)



q=queue.Queue()
visited = bloom_filter_check.BloomFilter(100, 0.01)
i_normal=0
i_webshell=0

def logger_fn():
    logging.basicConfig(filename="crawler.log", level=logging.INFO,format='%(asctime)s - %(levelname)s - %(message)s')
    logging.info("Crawler started")



def load_seed_from_json():
    lock1.acquire()
    print("Loading seed from json")
    global q, visited,i_normal,i_webshell
    with open("seed.json", "r") as f:
        data = json.load(f)
        for url in data["url"]:
            print(f"Adding {url} to queue")
            q.put(url)
            visited.add(url)
        i_normal = data["index_normal"]
        #i_webshell = data["index_webshell"]
    lock1.release()

def download_webpages(url):
    try:
        print(f"Downloading {url}")
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return None

def parse_webpage(html_content, base_url):
    #logging.info(f"Parsing {base_url}")
    print("Parsing webpage")
    global q, visited
    soup = BeautifulSoup(html_content, "html.parser")
    links = soup.find_all("a")
    for link in links:
        href = link.get("href")
        #logging.info(f"Found link: {href}")
        if href:
            full_url = urljoin(base_url, href)
            logging.info(f"Full URL: {full_url}")
            if full_url.startswith("http") and not visited.__contains__(full_url):
                print(f"Adding {full_url} to queue")
                visited.add(full_url)
                q.put(full_url)

def DNS_resolution(url):
    try:
        ip = socket.gethostbyname(url)
        return ip
    except Exception as e:
        print(f"Error resolving DNS for {url}: {e}")
        return None 


def store_normal_web_data_in_file(data,url):
    global i_normal
    #url_e=url.encode('utf-8')
    with open(f"data/web_data/data_{i_normal}.txt", "w") as f:
        f.write(data)
    #update_metadata(url,f'data_{i_normal}.txt')
    postgres_db.insert_data(connection, url, -1, f'data_{i_normal}.txt')
    i_normal+=1

def update_metadata(url,path):
    lock2.acquire()
    new_entry = {
    "url": url,
    "path": path,
    "criticality": -1
    }
    try:
        try:
            with open('metadata/data.json', 'r') as file:
                 data = json.load(file)
                 if "data" not in data:
                     data["data"] = []
        except (FileNotFoundError, json.JSONDecodeError):
            data = {"data": []}
            
        data["data"].append(new_entry)

        with open('metadata/data.json', 'w') as file:
             json.dump(data, file, indent=4)
    finally:
        lock2.release()
    
    

def store_webshell_data_in_file(data):
    global i_webshell
    with open(f"data/webshell_data/data_{i_webshell}.txt", "w") as f:
        f.write(data)
    i_webshell+=1
    


def update_normal_web_index(i):
    lock1.acquire()
    with open("seed.json", "r") as f:
        data = json.load(f)
        data["index_normal"] = i
    with open("seed.json", "w") as f:
        json.dump(data, f)
    lock1.release()

def update_webshell_index(i):
    lock1.acquire()
    with open("seed.json", "r") as f:
        data = json.load(f)
        data["index_webshell"] = i
    with open("seed.json", "w") as f:
        json.dump(data, f)
    lock1.release()



def start_app():
    while not q.empty():
        url = q.get(timeout=5)
        #logging.info(f"Processing {url}")
        html_content = download_webpages(url)
        '''if web_shell.scan_url_for_webshells(url):
            logging.info(f"Possible webshell found at {url}")
            store_webshell_data_in_file(html_content)
            continue'''
        
        if html_content:
            '''if web_shell.scan_file_for_webshell_content(html_content):
                logging.info(f"Possible webshell found at {url}")
                store_webshell_data_in_file(html_content)
                continue'''
            parse_webpage(html_content, url)
            store_normal_web_data_in_file(html_content,url)

def print_sys_status():
    while True:
        logging.info(f"Queue size: {q.qsize()}")
        logging.info(f"Visited size: {len(visited)}")
        update_normal_web_index(i_normal)
        update_webshell_index(i_webshell)
        time.sleep(2)
    

def crawl():
    logger_fn()
    load_seed_from_json()
    threads = []
    for _ in range(5):
        thread = threading.Thread(target=start_app)
        thread.start()
        threads.append(thread)

    thread=threading.Thread(target=print_sys_status)
    thread.start()
    thread.join()
    for thread in threads:
        thread.join()





    
    




