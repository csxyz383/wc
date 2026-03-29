import subprocess
import multiprocessing


def fn1():
    subprocess.run(['pip3', 'install', '-r', 'requirements.txt'])
    subprocess.run(['python3', 'main.py'])

def fn2():
    subprocess.run(['python3', 'iot_data_generator.py'])

def fn3():
    subprocess.run(['python3', 'log_analyser.py'])

def fn4():
    subprocess.run(['python3', '-m', 'http.server', '3000'], cwd='frontend')

def fn5():
    subprocess.run(['uvicorn', 'api_gateway:app', '--reload', '--port', '8000'])

if __name__ == "__main__":
    p1=multiprocessing.Process(target=fn1)
    p2=multiprocessing.Process(target=fn2)
    p3=multiprocessing.Process(target=fn3)
    p4=multiprocessing.Process(target=fn4)
    p5=multiprocessing.Process(target=fn5)

    p1.start()
    p2.start()
    p3.start()
    p4.start()
    p5.start()

    p1.join()
    p2.join()
    p3.join()
    p4.join()
    p5.join()
