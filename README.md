# Практическая работа № 4: анализаторы кода

Работа исследует основные исходные файлы двух проектов:

- [EXIF-metadata-analyzer](https://github.com/svthrn/EXIF-metadata-analyzer), Python, ревизия `50c397f7b71a3adc4f0527b68ad304dde0899253`;
- [furniture-webar-shop](https://github.com/svthrn/furniture-webar-shop), JavaScript, ревизия `0692130b4cdbe76cc649532117d4a07668c9c09f`.

## Состав репозитория

- `experiments/` — исходные копии и копии с преднамеренными дефектами; **не применять как исправления проектов**.
- `results/static/` — исходные отчёты шести линтеров и коды завершения.
- `results/dynamic/` — результаты проверок и профили CPU/памяти, включая выборочные профили выделений V8 `heap-profile.json`. Уточнённые Python-сценарии — в `isolated/`.
- Конфигурации анализаторов и сценарии в корне репозитория.

Графический Tk-интерфейс, 3D и AR не проверялись. Для фактической проверки репозиторий исходного Python-проекта должен находиться рядом с этим репозиторием: он содержит тестовый JPEG. Путь к исходным проектам и зафиксированные SHA-256 находятся в `experiments/manifest.json`.

## Повторение

Потребуются Python и Node.js; Ruff 0.16.0 закреплён в `requirements.txt`. Создайте виртуальное окружение `.venv`, установите зависимости из `requirements.txt` и выполните `npm ci --ignore-scripts`. После этого для динамических сценариев:

```bash
.venv/bin/python run_dynamic_python.py baseline
.venv/bin/python run_dynamic_python.py dynamic
node run_dynamic_js.cjs baseline
node run_dynamic_js.cjs dynamic
node run_heap_profile_js.cjs baseline
node run_heap_profile_js.cjs dynamic
```

Эти команды заменяют динамические результаты в `results/dynamic/`; перед повтором сохраните прежние отчёты. `prepare_experiments.py` и `run_static.py` специально отказываются перезаписывать существующие копии и отчёты; запускать их следует в новой копии рабочего каталога без этих выходных данных. Статические анализаторы возвращают ненулевой код при обнаружении замечаний: это не всегда ошибка запуска.
