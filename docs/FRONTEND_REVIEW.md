# Аудит интерфейса Skillbox

Исходный `templates_only.zip` взят из корня проекта. Подкаталог `materials/` на момент проверки был пуст. Оригинальные DOCX и ZIP оставлены на месте и исключены из Git. Вне рабочего дерева сохранены вторая копия ZIP и распакованный каталог `original/templates_only/`. SHA-256 архива — `98b2a580f6d6a432464dcb3044bc725eb39fa10bb4fd47b910ede4c1aa17f18e`.

## Инвентаризация

[Полный список 30 файлов с SHA-256](frontend.sha256) содержит 29 HTML и один CSS. Все HTML перенесены из `templates_only/` под `templates/` с сохранением относительных путей, `static/style.css` помещён в `static/`. Правило `-text` в `.gitattributes` исключает перекодировку окончаний строк. CSS, Bootstrap 5.3.0 и Font Awesome 5.15.4 подключены самими шаблонами. Ссылки на CDN сохранены.

| Файлы | Контекст и маршруты |
|---|---|
| `_base.html`, `registration/login.html`, `users/index.html` | `perms`, стандартная форма входа, `products_count`, `advertisements_count`, `leads_count`, `customers_count` |
| `products/products-*.html`, 5 файлов | `products`, `product`, `object.name/description/cost`, `/products/` |
| `ads/ads-*.html`, 6 файлов | `ads`, `ad`, `object.name/product/budget`, `/ads/`, `/ads/statistic/` |
| `leads/leads-*.html`, 5 файлов | `leads`, `lead`, `object.last_name/first_name/phone/email`, `/leads/` |
| `contracts/contracts-*.html`, 5 файлов | `contracts`, `contract`, `object.name/product/start_date/end_date/cost`, `/contracts/` |
| `customers/customers-*.html`, 5 файлов | `customers`, `customer`, `object.lead.*`, `/customers/` |
| `static/style.css` | `{% static 'style.css' %}` через staticfiles |

В каждом разделе есть `list`, `detail`, `create`, `edit` и `delete`. Списки ведут к `<pk>/`, создание — `new/`, изменение и подтверждение — `<pk>/edit/` и `<pk>/delete/`. Ссылки без конечного слеша на GET обрабатывает CommonMiddleware. Формы отправляют POST с `csrf_token` и выводят `form.as_p`, включая полевые и общие ошибки. Имена в навигации — `products.view_product`, `advertisements.view_advertisement`, `leads.view_lead`, `contracts.view_contract`, `customers.view_customer`.

## Решение от 13 декабря 2026 года

По ответу куратора шаблоны в `develop` остаются без изменений. Исправления хранятся отдельно в локальной ветке `feature/frontend-compliance`. Видеозапись и [отчёт](TEST_REPORT.md) относятся к исходным шаблонам. Таблица ниже сохраняет первоначальные предложения для истории. Их реализация не планируется в рамках текущей сдачи.

| Пункт исходного ТЗ | Ограничение | Минимальная правка после согласования |
|---|---|---|
| Страницы потенциальных клиентов, создание активного | У лида нет перехода на перевод | В `leads-list` дать менеджеру ссылку `/leads/<pk>/convert/` рядом с ещё свободным лидом. Различать однофамильцев по номеру |
| Страницы активных клиентов | `customers-list` предлагает независимое создание | Убрать эту кнопку и показывать номер клиента. Сейчас GET `/customers/new/` ведёт к лидам. POST принимает только подписанный выбор |
| Роли и статистика | Ссылка есть только в списке кампаний. Карточка кампании недоступна трём ролям | В `_base` добавить пункт по праву `view_statistics`. Учитывать права переходов в `users/index`, `ads-list` и `ads-statistic` |
| Статистика | Шаблон использует `ad.leads_count`, `ad.customers_count`, `ad.profit` и прочерк при NULL. Суммы отдельно не показаны | В `ads-statistic` дополнительно вывести `ad.revenue` и `ad.budget` без изменения формулы |
| Страницы контрактов | Только создание использует multipart. При редактировании браузер не передаёт содержимое выбранного файла | Добавить `enctype="multipart/form-data"` в `contracts-edit` |
| Детальные страницы | В пяти карточках есть изменение без удаления. Данные доступны только для чтения | Добавить ссылки на подтверждение удаления по праву. В `ads-detail` вывести канал и статус, в `leads-detail` отчество и кампанию, в `contracts-detail` дату подписания, просмотр и скачивание, в `customers-detail` лида и контракт |
| Роли и все списки | Действия видны без соответствующего разрешения, сервер возвращает 403 | Проверять `add_*`, `change_*` и `delete_*` у кнопок создания, правки и удаления |
| Авторизация | Ссылка выхода выполняет GET, Django возвращает 405, сессия сохраняется | В `_base` использовать POST-форму выхода с CSRF в том же стиле |

В исходнике «рекламные компании» встречается вместо «кампании». Эта правка текста не входит в необходимый минимум. Все оригиналы сохранены. После согласования изменений потребуется обновить процедуру сравнения с эталоном в CI, сохранив исходный манифест для истории.

## Места правок в оригиналах

Номера строк относятся к файлам из исходного ZIP. Первоначальное предложение касалось 14 шаблонов. Изменения в отдельной ветке не входят в `develop`.

| Путь от корня проекта | Строки |
|---|---|
| `templates/_base.html` | 50–55 |
| `templates/users/index.html` | 10, 21, 32, 43 |
| `templates/ads/ads-statistic.html` | 10–11 |
| `templates/contracts/contracts-edit.html` | 8 |
| `templates/leads/leads-list.html` | 7, 13–14 |
| `templates/customers/customers-list.html` | 6–8, 13–14 |
| `templates/ads/ads-list.html` | 7–8, 15 |
| `templates/products/products-list.html` и `templates/contracts/contracts-list.html` | 7, 14 |
| `templates/products/products-detail.html` | 13–15 |
| `templates/ads/ads-detail.html` и `templates/leads/leads-detail.html` | 10–15 |
| `templates/contracts/contracts-detail.html` и `templates/customers/customers-detail.html` | 10–15 |

## Проверка целостности

На Linux — `sha256sum --check docs/frontend.sha256` из корня. В PowerShell используйте следующий цикл.

```powershell
Get-Content docs/frontend.sha256 | ForEach-Object {
    $expected, $file = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
        throw "Изменён файл $file"
    }
}
```
