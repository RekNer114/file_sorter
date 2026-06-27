from pathlib import Path
import ollama
import time
import logging
import json
import shutil
from pathlib import Path


logger = logging.getLogger(__name__)


def add_file(file:Path, files:list):
    file_info = {"path" : file.absolute(),
                "name" : file.name, 
                "ext" : file.suffix,
                "size_kb" : file.stat().st_size}
    
    
    files.append(file_info)    
    


def scan_files(folder : str) -> list:
    p = Path(folder)
    
    files_list = []

    for file in p.iterdir():
        if(file.is_file()):
            add_file(file, files_list)
    
    return files_list


def get_files_str(files : list) -> list:
    result = []

    for file in files:
        name = file.get("name")
        size = file.get("size_kb")
        result.append(f"{name} ({size})") 
    return result


def build_sorting_prompt(files_names : list) -> str:
    return f'''
    
            Return a single JSON array containing ALL files. No text before or after. No explanation.
        Output format:
        [{{"name": "exact_original_filename.pdf", "new_name": "invoice_2024.pdf", "folder": "finances"}}]
        
        Rules:
        - 
        - "name" must be the EXACT original filename, do not change it
        - "new_name" is your suggested meaningful name
        - "folder" is a category folder name
        
        Files:
        {"\n".join(files_names)}
        
    '''


def ask_ollama(files : list) -> str:

    files_names = get_files_str(files)
    prompt = build_sorting_prompt(files_names)
    ollama_model = 'llama3.2:3b'

    logger.debug("Starting timer...")
    start = time.time()

    
    response = ollama.chat(model=ollama_model, messages=[
    {'role': 'user',
      'content':
       prompt
    }
    ])

    end = time.time()
    logger.debug(f"It took {end - start}%.2f ms to process this prompt with {ollama_model}")
    
    answer = response['message']['content']
    logger.debug(answer)

    return answer


def parse_json(list_str : str) -> list:
    start_idx = list_str.index('[')
    end_idx = list_str.rindex(']')

    json_data = list_str[start_idx:end_idx+1]
    
    return json.loads(json_data)

def move_file(new_file : dict, path : str):
    base_folder = Path(path).parent

    new_folder_path = f"{base_folder}/{new_file["folder"]}"
    
    folder_path = Path(new_folder_path)
    folder_path.mkdir(parents=True, exist_ok=True)

    if (not folder_path.exists()): 
        logger.error("error occured during creation of the new folder")
        return
    

    new_dest=f"{new_folder_path}/{new_file["new_name"]}" 

    #move_file
    shutil.move(path, new_dest)




def main():
    files = scan_files("C:/Users/RekNer/Desktop/test")
    new_files_list = parse_json(ask_ollama(files[:5]))
    files_map = {f["name"] : f  for f in files}

    for new_file in new_files_list:
        original = files_map[new_file["name"]]
        move_file(new_file, original["path"])
    
   

def configure_logging():
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s %(levelname)s [%(name)s] - %(message)s"
    )
    logger.setLevel(logging.DEBUG)


if __name__ == '__main__':
    configure_logging()
    main()