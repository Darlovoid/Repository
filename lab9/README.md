## Запуск

Сервер:

```bash
cd lab9
python server.py
```

Клиент — в другом терминале:

```bash
python client.py
```

Другие адрес/порт:

```bash
python server.py --port 5050
python client.py --port 5050
```

Тестирование

```bash
pip install -r requirements.txt
python -m pytest -q
```

