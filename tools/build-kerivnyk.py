#!/usr/bin/env python3
"""Збирає сторінку керівника (kerivnyk.html) з версії для слухачів (index.html).

Сторінка керівника — повна версія тренажера: пульт інструктора, редактор сценаріїв,
налаштування, отримання результатів слухачів із Google-таблиці. Ключ викладача
не зберігається в коді: керівник вводить його в пульті, і він лишається лише в його браузері.

Відмінності від index.html:
  - TLP_CONFIG без cadet: true (повна версія), адреса Google Apps Script та сама;
  - ключ викладача можна ввести в пульті (кнопка «Ввести ключ викладача»);
  - окремі ключі localStorage (префікс tlp-k.), щоб дані керівника і слухача
    в одному браузері не змішувалися і пульт не надсилав чужі сеанси в таблицю;
  - заголовок «TLP Trainer · Керівник» і noindex для пошукових систем.

Після кожного оновлення index.html запустіть:  python3 tools/build-kerivnyk.py
Якщо в новому index.html змінився код, який тут замінюється, скрипт зупиниться з помилкою
і нічого не запише.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'index.html'
DST = ROOT / 'kerivnyk.html'


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f'Помилка: «{what}» знайдено {n} раз(и) замість 1. kerivnyk.html не змінено.')
    return text.replace(old, new)


def main():
    s = SRC.read_text(encoding='utf-8')

    # 1. Повна версія замість версії для слухачів; адреса скрипта та сама.
    m = re.search(r"window\.TLP_CONFIG = \{ cadet: true, reportUrl: '(https://script\.google\.com/macros/s/[\w-]+/exec)' \};", s)
    if not m:
        sys.exit('Помилка: не знайдено TLP_CONFIG з cadet: true і адресою Google Apps Script. kerivnyk.html не змінено.')
    s = s.replace(m.group(0), "window.TLP_CONFIG = { leader: true, reportUrl: '" + m.group(1) + "' };")

    # 2. Заголовок вкладки і заборона індексації.
    s = replace_once(s, '<title>TLP Trainer</title>',
                     '<title>TLP Trainer · Керівник</title>\n<meta name="robots" content="noindex, nofollow">',
                     'заголовок сторінки')

    # 3. Окреме сховище браузера для сторінки керівника.
    s = replace_once(s, "const P = 'tlp.';", "const P = 'tlp-k.';", 'префікс сховища Store')
    s = replace_once(s, "'tlp.report-sent.v1'", "'tlp-k.report-sent.v1'", 'ключ надісланих результатів')
    s = replace_once(s, "  const SYNC = 'tlp.report-sync.v1';\n",
                     "  const SYNC = 'tlp-k.report-sync.v1';\n  const KEY = 'tlp-k.report-key.v1';\n",
                     'ключ синхронізації')
    s = replace_once(s, "BroadcastChannel('tlp-sync')", "BroadcastChannel('tlp-k-sync')", 'канал між вкладками')

    # 4. Ключ викладача: із local-config.js (як раніше) або введений у пульті й збережений у браузері.
    s = replace_once(
        s,
        "key() { return String((window.TLP_LOCAL && window.TLP_LOCAL.reportKey) || ''); },",
        "key() { return String((window.TLP_LOCAL && window.TLP_LOCAL.reportKey) || get(KEY, '') || ''); },\n"
        "    /** Ключ, введений у пульті (а не з local-config.js). */\n"
        "    storedKey() { return !(window.TLP_LOCAL && window.TLP_LOCAL.reportKey) && !!get(KEY, ''); },\n"
        "    setKey(v) { v = String(v || '').trim(); if (v) set(KEY, v); else { try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } } },",
        'Report.key()')

    # 5. Діалог введення ключа в пульті.
    s = replace_once(
        s,
        "    fetchResults(full, quiet) {",
        "    /** Сторінка керівника: ключ викладача вводиться тут і зберігається лише в цьому браузері. */\n"
        "    askKey() {\n"
        "      const inp = UI.input({ type: 'password', placeholder: 'ключ із коду Google Apps Script' });\n"
        "      inp.setAttribute('autocomplete', 'off');\n"
        "      const save = () => {\n"
        "        const v = inp.value.trim();\n"
        "        if (!v) { UI.toast('Введіть ключ викладача.', 'warn'); return false; }\n"
        "        T.Report.setKey(v); this._fetchedOnce = true; this.render(); this.fetchResults(false, false);\n"
        "      };\n"
        "      inp.addEventListener('keydown', e => { if (e.key === 'Enter') { const b = U.$('#modal-root .modal-f .btn.primary'); if (b) b.click(); } });\n"
        "      UI.modal({ title: 'Ключ викладача', body: h('div', null, UI.label('Ключ викладача', inp),\n"
        "          h('p', { class: 'muted', style: { marginTop: '8px' } }, 'Той самий ключ, що вказано в коді Google Apps Script. Зберігається лише в цьому браузері.')),\n"
        "        buttons: [{ text: 'Скасувати', value: null }, { text: 'Зберегти', cls: 'primary', onClick: save }] });\n"
        "    },\n"
        "    fetchResults(full, quiet) {",
        'Console.fetchResults')

    # 6. Невірний ключ: забути його, щоб знову з’явилася кнопка введення.
    s = replace_once(
        s,
        ".catch(e => UI.toast('Результати не отримано: ' + U.esc(e.message) + '.', 'error', 7000))",
        ".catch(e => {\n"
        "          UI.toast('Результати не отримано: ' + U.esc(e.message) + '.', 'error', 7000);\n"
        "          if (/ключ викладача не збігається/.test(e.message) && T.Report.storedKey()) { T.Report.setKey(''); this.render(); }\n"
        "        })",
        'обробка помилки отримання')

    # 7. Кнопки «Ввести ключ» / «Змінити ключ» у шапці пульта.
    s = replace_once(
        s,
        "            T.Report && T.Report.canFetch() ? UI.btn('⟳ Отримати результати (Google)'",
        "            T.Report && T.Report.url() && !U.viewer() && !T.Report.canFetch() ? UI.btn('🔑 Ввести ключ викладача', () => this.askKey(), 'sm primary') : null,\n"
        "            T.Report && T.Report.storedKey() ? UI.btn('Змінити ключ', () => this.askKey(), 'sm', { title: 'Ключ викладача зберігається лише в цьому браузері.' }) : null,\n"
        "            T.Report && T.Report.canFetch() ? UI.btn('⟳ Отримати результати (Google)'",
        'кнопки пульта')

    # 8. Підказка в пульті, поки ключ не введено.
    s = replace_once(
        s,
        "          : T.Report && T.Report.url() && U.viewer()",
        "          : T.Report && T.Report.url() && !U.viewer()\n"
        "            ? 'Щоб отримувати результати слухачів із Google-таблиці, натисніть «Ввести ключ викладача» і введіть ключ із коду Google Apps Script. Ключ зберігається лише в цьому браузері; результати оновлюються під час кожного відкриття пульта.'\n"
        "          : T.Report && T.Report.url() && U.viewer()",
        'підказка пульта')

    DST.write_text(s, encoding='utf-8')
    print(f'Готово: {DST.name} ({len(s.encode("utf-8")):,} байт)')


if __name__ == '__main__':
    main()
