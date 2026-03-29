import os
import re
import math
import requests
import logging


SUSPICIOUS_KEYWORDS = [
    r"eval\(", r"base64_decode\(", r"system\(", r"shell_exec\(",
    r"passthru\(", r"exec\(", r"popen\(", r"assert\(",
    r"Request\.Item", r"WScript\.Shell"
]

def calculate_entropy(data):
    if not data:
        return 0
    entropy = 0
    for x in range(256):
        p_x = float(data.count(chr(x))) / len(data)
        if p_x > 0:
            entropy += - p_x * math.log(p_x, 2)
    return entropy

def scan_file_for_webshell(filepath):
    try:
        with open(filepath, 'r', errors='ignore') as f:
            content = f.read()

        for keyword in SUSPICIOUS_KEYWORDS:
            if re.search(keyword, content, re.IGNORECASE):
                logging.info(f"[!] Suspicious keyword '{keyword}' found in {filepath}")
        
        entropy = calculate_entropy(content)
        if entropy > 5.5:
            logging.info(f"[!] High entropy ({entropy:.2f}) detected in {filepath} - possible obfuscation")
            
    except Exception as e:
        logging.info(f"Error reading {filepath}: {e}")

def scan_file_for_webshell_content(content):
        for keyword in SUSPICIOUS_KEYWORDS:
            if re.search(keyword, content, re.IGNORECASE):
                logging.info(f"[!] Suspicious keyword '{keyword}'")
                return 1

        entropy = calculate_entropy(content)
        if entropy > 5.5:
            logging.info(f"[!] High entropy ({entropy:.2f}) detected - possible obfuscation")
            return 2
        return -1

def scan_directory(directory):
    """Recursively scans a directory for web files."""
    web_extensions = ['.php', '.asp', '.aspx', '.jsp', '.py']
    for root, _, files in os.walk(directory):
        for file in files:
            if any(file.endswith(ext) for ext in web_extensions):
                filepath = os.path.join(root, file)
                scan_file_for_webshell(filepath)


COMMON_WEBSHELLS = [
    "cmd.php", "shell.php", "c99.php", "r57.php", 
    "b374k.php", "wso.php", "up.php"
]

def scan_url_for_webshells(base_url):
    print(f"Scanning {base_url} for common webshell endpoints...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    for webshell in COMMON_WEBSHELLS:
        url = f"{base_url.rstrip('/')}/{webshell}"
        try:
            response = requests.get(url, headers=headers, timeout=5)
            if response.status_code == 200:
                logging.info(f"[!] WARNING: Possible webshell found at {url}")
                return True
        except requests.RequestException as e:
            print(f"Error connecting to {url}: {e}")
    return False

