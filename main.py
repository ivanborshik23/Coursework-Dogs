import requests
import json
import os
from tqdm import tqdm
from datetime import datetime

class DogAPI:
    
    BASE_URL = "https://dog.ceo/api/breed"

    def __init__(self, breed):
        self.breed = breed

    def get_sub_breeds(self):
        url = f"{self.BASE_URL}/{self.breed}/list"
        response = requests.get(url)
        if response.status_code == 200:
            return response.json().get('message', [])
        return []

    def get_image_url(self, sub_breed=None):
        if sub_breed:
            url = f"{self.BASE_URL}/{self.breed}/{sub_breed}/images/random"
        else:
            url = f"{self.BASE_URL}/{self.breed}/images/random"
            
        response = requests.get(url)
        if response.status_code == 200:
            return response.json().get('message')
        return None

class YaDiskClient:
    
    API_BASE_URL = "https://cloud-api.yandex.net/v1/disk/resources"

    def __init__(self, token):
        self.headers = {
            'Authorization': f'OAuth {token}'
        }

    def create_folder(self, folder_name):
        params = {'path': folder_name}
        response = requests.put(self.API_BASE_URL, headers=self.headers, params=params)
        return response.status_code

    def upload_from_url(self, file_url, folder_name, file_name):
        upload_url = f"{self.API_BASE_URL}/upload"
        params = {
            'path': f"{folder_name}/{file_name}",
            'url': file_url
        }
        response = requests.post(upload_url, headers=self.headers, params=params)
        
        if response.status_code == 202:
            return True
        return False

def get_file_info(url):
    try:
        response = requests.head(url)
        return response.headers.get('Content-Length', 'unknown')
    except requests.RequestException:
        return 'unknown'

def main():
    print("Программа резервного копирования фотографий собак.")
    
    token = ""
    token_file = "token.txt"
    
    if os.path.exists(token_file):
        try:
            with open(token_file, 'r', encoding='utf-8') as f:
                token = f.read().strip()
                print(f"Токен успешно загружен из файла {token_file}.")
        except Exception as e:
            print(f"Ошибка чтения токена из файла: {e}")
    
    if not token:
        token = input("Введите ваш токен Яндекс.Диска: ").strip()

    if not token:
        print("Ошибка: Токен отсутствует. Завершение программы.")
        return

    breed_input = input("Введите породу собаки (на английском, например, spaniel или hound): ").strip().lower()

    if not breed_input:
        print("Ошибка: Порода обязательна для ввода.")
        return

    dog_api = DogAPI(breed_input)
    yandex_disk = YaDiskClient(token)

    print(f"Поиск подпород для {breed_input}...")
    sub_breeds = dog_api.get_sub_breeds()
    
    photos_to_upload = []

    if sub_breeds:
        print(f"Найдено подпород: {len(sub_breeds)}. Получаем фото для каждой...")
        for sub in sub_breeds:
            img_url = dog_api.get_image_url(sub_breed=sub)
            if img_url:
                photos_to_upload.append({
                    'url': img_url, 
                    'breed_name': f"{breed_input}_{sub}"
                })
    else:
        print("Подпород не найдено. Получаем одно фото основной породы...")
        img_url = dog_api.get_image_url()
        if img_url:
            photos_to_upload.append({
                'url': img_url, 
                'breed_name': breed_input
            })

    if not photos_to_upload:
        print("Не удалось получить ссылки на фотографии (возможно, неверное имя породы).")
        return

    folder_name = breed_input
    yandex_disk.create_folder(folder_name)
    print(f"Папка '{folder_name}' на Яндекс.Диске создана (или уже существует).")

    json_result = []

    print("Начинаем загрузку фотографий на Яндекс.Диск...")
    
    for photo in tqdm(photos_to_upload, desc="Загрузка", unit="pic"):
        img_url = photo['url']
        
        original_filename = img_url.split('/')[-1]
        final_filename = f"{photo['breed_name']}_{original_filename}"
        
        success = yandex_disk.upload_from_url(img_url, folder_name, final_filename)
        
        if success:
            file_size = get_file_info(img_url)
            
            json_result.append({
                "file_name": final_filename,
                "size": file_size,
                "status": "success"
            })
        else:
             json_result.append({
                "file_name": final_filename,
                "status": "error"
            })

    with open('uploaded_photos.json', 'w', encoding='utf-8') as f:
        json.dump(json_result, f, ensure_ascii=False, indent=4)

    print(f"\nГотово! Загружено файлов: {len(json_result)}")
    print("Отчет сохранен в файл 'uploaded_photos.json'")

if __name__ == "__main__":
    main()