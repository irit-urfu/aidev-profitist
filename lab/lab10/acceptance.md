# Протокол полной приёмки MVP

## Версия и среда

Код зафиксирован на c6f380588f857ae1d02abb4be3ff1d89030dea7b. Последующие изменения — только документы, статусы и доказательства. SHA-256 runtime-файлов: [runtime-manifest.json](runtime-manifest.json). Образ тестового стенда: sha256:78f475c586db114cc56e3ae8198557aac1412fa7833a9884b35aebadac2bc939.

macOS: Python 3.14.6, новое /private/tmp/profitist-lab10-clean без pip/runtime-зависимостей. Изолированный Linux: Python 3.14.11, Node 24.24.0, Chromium 156.0.8078.149 из Debian, Playwright 1.66.0, Lighthouse 13.8.0. Docker-стенд ограничен 2 CPU и 4294967296 байт памяти, без внешней сети. Нагрузка идёт из отдельного k6-контейнера в сетевое пространство сервера (только loopback). Это тестовая среда, production не затронут.

## Основные команды и результаты

```sh
python3 -m venv --without-pip /private/tmp/profitist-lab10-clean
PYTHONPATH=src /private/tmp/profitist-lab10-clean/bin/python -m unittest discover -s tests -v
/private/tmp/profitist-lab10-clean/bin/python -m compileall -q src tests scripts
node --check frontend/app.js
```

[clean-final.txt](clean-final.txt): 52 теста, OK. Все исходные 42 теста сохранены. Дополнены настоящий HTTP, данные 200 направлений, валидация и сортировки. Compileall и node --check — код 0.

```sh
docker build -f Dockerfile.test -t profitist-lab10-test:local .
docker run --rm --network none --cpus 2 --memory 4g --cap-drop ALL --security-opt no-new-privileges -v "$PWD/lab/lab10:/workspace/lab/lab10" profitist-lab10-test:local
```

[browser-green.txt](browser-green.txt): 13 групп, OK, без pageerror. Включены С1–С3, все сортировки, ошибки полей, оба сбоя загрузки и повтор, фильтры, пустой результат и восстановление, карточка/расчёт/месяцы, прямые ссылки/404/снятое, возврат и перезагрузка, повреждённая сессия. Дата устройства в E2E явно 15.01.2027, отдельная поездка в феврале различает источники месяца. На 360 px и 1440 px нет overflow, проверяемые управляющие элементы >=44×44; [снимки](images/). НФТ-5 пройден.

```sh
docker run --rm --network none --cpus 2 --memory 4g --cap-drop ALL --security-opt no-new-privileges -v "$PWD/lab/lab10:/workspace/lab/lab10" profitist-lab10-test:local node scripts/lighthouse.mjs
```

[lighthouse.txt](lighthouse.txt), полные JSON трёх запусков и [summary](lighthouse-summary.json): стандартный мобильный Performance 94, 100, 100; медиана 100 >=80. НФТ-6 пройден. Эти показатели относятся к первой форме; пользовательские метрики ими не заменяются.

## Нагрузка НФТ-1/2

Подготовленный набор [scripts/load_server.py](../../scripts/load_server.py): 200 опубликованных направлений, все участвуют в успешном подборе. Бизнес-формула, HTTP и каталог те же; используется публичный вход подготовленных данных WebDataset. Серверу выделены 2 CPU/4 ГБ. k6 image закреплён digest sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e.

```sh
docker run -d --name profitist-lab10-final-load --network none --cpus 2 --memory 4g --cap-drop ALL --security-opt no-new-privileges profitist-lab10-test:local python scripts/load_server.py
# Перед нагрузкой GET /api/destinations/load-199?month=1 должен ответить 200.
docker run --rm --user "$(id -u):$(id -g)" --network container:profitist-lab10-final-load --cap-drop ALL --security-opt no-new-privileges -v "$PWD/scripts/load.k6.js:/load.js:ro" -v "$PWD/lab/lab10:/evidence" grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e run --summary-export=/evidence/load-summary.json /load.js
```

Разгон до 50 VU — 1 минута, затем 5 минут при 50 VU. Checks требуют HTTP200 и ровно 200 результатов, отдельные p95 <1000 мс для search/card, server_5xx=0 и http_req_failed=0. [readiness](load-readiness.txt), [ресурсы](load-resources.json), [полный журнал](load.txt), [метрики](load-summary.json). Итог окончательного цикла: код k6 0, 29352 HTTP-запроса, 44028/44028 проверок, 14676 итераций, 0 прерванных. p95 подбора 18.50 мс, карточки 12.09 мс, общий p95 15.72 мс. 5xx = 0, failed requests = 0. Оба НФТ-1/2 пройдены на указанном тестовом стенде. Сам цикл 6m00.6s, включая завершение итераций. Пороги сохранены без изменения.

Первый цикл [load-first.txt](load-first.txt) не прошёл: два connection refused до готовности сервера. Порог не ослаблялся. Этот цикл не является доказательством приёмки.

## Перезапуск, безопасность и непроверенное

[restart.txt](restart.txt): два запуска на одном порту, HTTP200, старт 0.0171/0.0072 с. Каталог восстанавливается из кода, миграций и persistent-записей нет. Временные контейнеры приёмки останавливаются после проверок; сервис запускается локально по README.

HTTP-тесты проверяют неизвестные/черновые карточки и пути, traversal, JSON и слишком большое тело, большие числа в JSON, OPTIONS/DELETE, CSP и nosniff. Во время браузерной приёмки сеть контейнера отключена, все ресурсы локальные. Суммы заново рассчитывает сервер. Секретов, cookies авторизации, внешнего API, учётных записей и файлов пользовательских данных нет. npm audit для runtime-зависимостей: 0 уязвимостей. Это smoke-аудит, не полный pentest.

Не проверены M1/M3/M4 на пяти реальных новых пользователях и эксплуатационные метрики production. Не проводился реальный выпуск. Неприменимы миграции и восстановление БД. Тестовая среда и демонстрационные данные не объявляются production-ready. T-003/T-004/T-008 и результат ДЗ 10 приняты владельцем 12.12.2026 ответом «принимаю»; статус — готов. Указанные непроверенные показатели остаются непроверенными.
