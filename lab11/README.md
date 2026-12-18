## Запуск

```bash
cd "C:\Users\azaro\OneDrive\Рабочий стол\PyProjects\lab11"
pip install -r requirements.txt
python app.py
```

Клиент — в отдельном терминале:

```bash
python client.py
```

CDN-сервер — в третьем терминале:

```bash
python cdn_server.py
```

Redis (при наличии Docker):

```bash
docker compose up -d redis
```


Тестирование

```bash
python -m pytest -q
```