# Данные расчёта

Данные существуют в памяти на один вызов, БД и миграции этому компоненту не требуются. Правила — БП-2 и числовая часть БП-4. Даты прошлого проверяются будущим валидатором запроса, сам расчёт воспроизводим для любых календарных дат.

| Тип | Поля и ограничения |
|---|---|
| PricingRequest, неизменяемый dataclass | departure и return_date — строго datetime.date, datetime не допускается. Возврат позже вылета. travelers — int от 1 до 10. flight_rub и daily_rub — int ≥ 0. budget_rub — int > 0. bool, дроби, строки и None исключены. |
| PriceBreakdown, неизменяемый dataclass | days — положительный int. flights_rub = flight_rub × travelers. living_rub = daily_rub × days × travelers. total_rub = flights_rub + living_rub. within_budget — bool, total_rub ≤ budget_rub. |
| PricingError, ValueError | field — имя неверного поля, code — код из api.md. Сообщение содержит поле и код. |

PricingRequest представляет только расчётные параметры запроса. Каталог передаёт flight_rub и daily_rub из записи пары «город вылета — направление». Идентификатор направления и опубликованность остаются ответственностью каталога и подбора. Цена не зависит от месяца просмотра климата. Python int обеспечивает точное сложение и умножение без машинного переполнения.

## Каталог

Один подготовленный в памяти снимок записей. СУБД и миграции не добавляются.

Destination — frozen dataclass. Поля id, city, country, holiday_type, description, photo — непустые строки. holiday_type принадлежит море/горы/город/природа. visa принадлежит не нужна/по прилёту/электронная/нужна заранее. daily_rub — строго int ≥ 0. entry_conditions — None либо строка. status — published/draft/withdrawn. id уникален внутри одного каталога.

DestinationCard — frozen dataclass с теми же содержательными полями и available: bool вместо status. Даты, перелёты, климат и расчёт к этому представлению не относятся. Для ФТ-11 климат будет получен отдельным контрактом следующего среза. Снятое направление сохраняет описание, его доступность явно обозначена.

Валидация исходного каталога выполняется Catalog при создании. Модели сами не читают сеть, файлы и часы.

## Подбор ДЗ 9

Flight — frozen dataclass с city, destination_id и flight_rub (целые рубли ≥0). Пара city/destination_id уникальна, строки непустые. Flight описывает оценку туда-обратно на одного.

SearchRequest — frozen dataclass с city, departure, return_date, travelers, budget_rub, holiday_type="любой", visa_free=False. Расчётные типы и диапазоны проверяются существующим Pricing. city принадлежит списку spec.md, holiday_type — любой/море/горы/город/природа, visa_free строго bool. Проверку сегодняшней даты будущая форма выполняет отдельно, исторические даты допустимы для воспроизводимого подбора.

SearchResult — frozen dataclass с card: DestinationCard и price: PriceBreakdown. Это результат одного направления для запроса, без состояния сессии.

## Веб-представления ДЗ 10

К существующим immutable DTO без изменения их полей добавляется подготовленный WebCatalog: Catalog + ids + Flight, отображение (город,id) → {duration_minutes:int>0,direct:bool}, id → 12 Climate(month:int 1–12,temperature_c:number,precipitation_mm:number>=0). Для каждого направления все 12 месяцев; проверка выполняется при загрузке набора. Цены и режимы учебные, не актуальные предложения.

Новые HTTP-представления определены в api.md. Card/PriceBreakdown сериализуются по именам dataclass; climate содержит temperature_c/precipitation_mm, flight — duration_minutes/direct. Денежные поля остаются int. Фото — разрешённые локальные /assets/*.jpg. Каталог read-only, до 200 направлений. sessionStorage — состояние только текущей вкладки, не база пользовательских данных; повреждённая запись удаляется, форма доступна снова. Схемы БД и миграции неприменимы.

Подготовленный WebDataset передаётся WebService через конструктор (по умолчанию демонстрационный). Он содержит records, flights, flight_info и climate. Это тот же WebCatalog из описания выше, отдельный DTO нужен для передачи 200 опубликованных записей в тестовом стенде без аварийных флагов приложения и изменения приватных полей. Стенд меняет только входные данные; обработчик и бизнес-логика те же.
