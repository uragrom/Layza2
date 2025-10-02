import keyboard
import pyautogui
import pyperclip
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pystray
from PIL import Image, ImageDraw
import os
import json

# Расширенные словари для преобразования между русской и английской раскладками
ru_to_en = {
    'й': 'q', 'ц': 'w', 'у': 'e', 'к': 'r', 'е': 't', 'н': 'y', 'г': 'u', 'ш': 'i',
    'щ': 'o', 'з': 'p', 'х': '[', 'ъ': ']', 'ф': 'a', 'ы': 's', 'в': 'd', 'а': 'f',
    'п': 'g', 'р': 'h', 'о': 'j', 'л': 'k', 'д': 'l', 'ж': ';', 'э': "'", 'я': 'z',
    'ч': 'x', 'с': 'c', 'м': 'v', 'и': 'b', 'т': 'n', 'ь': 'm', 'б': ',', 'ю': '.',
    '.': '/', ',': ',', '?': '?', ' ': ' ', '\n': '\n', '\t': '\t',
    'Й': 'Q', 'Ц': 'W', 'У': 'E', 'К': 'R', 'Е': 'T', 'Н': 'Y', 'Г': 'U', 'Ш': 'I',
    'Щ': 'O', 'З': 'P', 'Х': '{', 'Ъ': '}', 'Ф': 'A', 'Ы': 'S', 'В': 'D', 'А': 'F',
    'П': 'G', 'Р': 'H', 'О': 'J', 'Л': 'K', 'Д': 'L', 'Ж': ':', 'Э': '"', 'Я': 'Z',
    'Ч': 'X', 'С': 'C', 'М': 'V', 'И': 'B', 'Т': 'N', 'Ь': 'M', 'Б': '<', 'Ю': '>',
    '!': '!', '@': '@', '#': '#', '$': '$', '%': '%', '^': '^', '&': '&', '*': '*',
    '(': '(', ')': ')', '-': '-', '=': '=', '+': '+', '\\': '\\', '/': '/', '|': '|',

    # Добавляем символы, которые вы запросили
    '.': '/', ',': 'm,', ';': 'ж', 'ж': ';', 'б': ',', ',': 'б',
    ':': 'Ж', 'Ж': ':', '<': 'Б', 'Б': '<', '>': 'Ю', 'Ю': '>',
    '?': '/', '/': '.', '"': 'Э', 'Э': '"'
}

# Создаём обратный словарь (с английского на русский)
en_to_ru = {}
for k, v in ru_to_en.items():
    # Проверяем, есть ли уже такой ключ в словаре
    # Если есть несколько соответствий, приоритет отдаем основной раскладке
    if v not in en_to_ru:
        en_to_ru[v] = k

# Флаг для отслеживания состояния программы
running = True
status_text = None
root = None
hotkey_active = True
tray_icon = None

# Конфигурация по умолчанию
CONFIG_FILE = "keyboard_converter_config.json"
DEFAULT_CONFIG = {
    "hotkey": "ctrl+k",
    "icon_path": None,
    "hotkey_active": True
}


# Загружаем конфигурацию
def load_config():
    """Загружает конфигурацию из файла"""
    global current_hotkey, icon_path, hotkey_active

    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)

            current_hotkey = config.get("hotkey", DEFAULT_CONFIG["hotkey"])
            icon_path = config.get("icon_path", DEFAULT_CONFIG["icon_path"])
            hotkey_active = config.get("hotkey_active", DEFAULT_CONFIG["hotkey_active"])
        else:
            # Используем значения по умолчанию
            current_hotkey = DEFAULT_CONFIG["hotkey"]
            icon_path = DEFAULT_CONFIG["icon_path"]
            hotkey_active = DEFAULT_CONFIG["hotkey_active"]

    except Exception as e:
        print(f"Ошибка загрузки конфигурации: {e}")
        current_hotkey = DEFAULT_CONFIG["hotkey"]
        icon_path = DEFAULT_CONFIG["icon_path"]
        hotkey_active = DEFAULT_CONFIG["hotkey_active"]


def save_config():
    """Сохраняет текущую конфигурацию в файл"""
    try:
        config = {
            "hotkey": current_hotkey,
            "icon_path": icon_path,
            "hotkey_active": hotkey_active
        }

        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    except Exception as e:
        print(f"Ошибка сохранения конфигурации: {e}")


# Загружаем конфигурацию при старте
load_config()


def convert_text(text):
    """Преобразует текст между русской и английской раскладками"""
    # Определяем, какая раскладка преобладает в тексте
    ru_chars = sum(1 for c in text if c in ru_to_en)
    en_chars = sum(1 for c in text if c in en_to_ru)

    result = ""

    # Если больше русских символов, преобразуем в английскую раскладку
    if ru_chars >= en_chars:
        for char in text:
            result += ru_to_en.get(char, char)
        conversion_type = "RU → EN"
    # Иначе преобразуем в русскую раскладку
    else:
        for char in text:
            result += en_to_ru.get(char, char)
        conversion_type = "EN → RU"

    return result, conversion_type


def swap_layout():
    """Обрабатывает нажатие горячих клавиш и выполняет преобразование текста"""
    if not hotkey_active:
        return

    try:
        # Сохраняем исходное содержимое буфера обмена
        original_clipboard = pyperclip.paste()

        # Копируем выделенный текст
        pyautogui.hotkey('ctrl', 'c')
        # Небольшая задержка для обновления буфера обмена
        time.sleep(0.3)

        # Получаем выделенный текст
        selected_text = pyperclip.paste()

        if selected_text and selected_text != original_clipboard:
            # Преобразуем текст
            converted_text, conversion_type = convert_text(selected_text)

            # Помещаем преобразованный текст в буфер обмена
            pyperclip.copy(converted_text)

            # Вставляем преобразованный текст
            pyautogui.hotkey('ctrl', 'v')

            # Обновляем статус
            if status_text:
                status_text.set(f"Последнее преобразование: {conversion_type} ({len(selected_text)} символов)")

            # Задержка перед восстановлением буфера обмена
            time.sleep(0.3)
            pyperclip.copy(original_clipboard)
        else:
            if status_text:
                status_text.set("Нет выделенного текста или буфер обмена не изменился")

    except Exception as e:
        if status_text:
            status_text.set(f"Ошибка: {str(e)}")
        print(f"Ошибка в swap_layout: {e}")


def toggle_hotkey():
    global hotkey_active
    hotkey_active = not hotkey_active
    save_config()  # Сохраняем изменение состояния
    if status_text:
        if hotkey_active:
            status_text.set(f"Горячие клавиши активированы ({current_hotkey})")
        else:
            status_text.set("Горячие клавиши деактивированы")


def change_hotkey():
    """Открывает окно для смены горячих клавиш"""
    global current_hotkey

    hotkey_window = tk.Toplevel(root)
    hotkey_window.title("Смена горячих клавиш")
    hotkey_window.geometry("350x200")
    hotkey_window.configure(bg='#2b2b2b')
    hotkey_window.attributes('-topmost', True)

    frame = tk.Frame(hotkey_window, bg='#2b2b2b', padx=20, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)

    label = tk.Label(frame, text="Введите новое сочетание клавиш:",
                     bg='#2b2b2b', fg='#ffffff', font=("Arial", 10))
    label.pack(pady=(0, 10))

    entry = tk.Entry(frame, bg='#3c3c3c', fg='#ffffff', insertbackground='#ffffff',
                     font=("Arial", 11), relief=tk.FLAT, bd=2)
    entry.insert(0, current_hotkey)
    entry.pack(pady=(0, 10), fill=tk.X)

    info_label = tk.Label(frame,
                          text="Примеры: ctrl+k, alt+space, ctrl+shift+l",
                          bg='#2b2b2b', fg='#888888', font=("Arial", 8))
    info_label.pack(pady=(0, 20))

    def apply_hotkey():
        global current_hotkey
        new_hotkey = entry.get().strip().lower()

        if new_hotkey:
            try:
                # Удаляем старую горячую клавишу
                keyboard.remove_hotkey(current_hotkey)

                # Устанавливаем новую
                keyboard.add_hotkey(new_hotkey, swap_layout)
                current_hotkey = new_hotkey

                # Сохраняем новую горячую клавишу
                save_config()

                if status_text:
                    status_text.set(f"Горячие клавиши изменены на: {current_hotkey}")

                hotkey_window.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось установить горячие клавиши: {str(e)}")
        else:
            messagebox.showwarning("Предупреждение", "Введите корректное сочетание клавиш")

    button_frame = tk.Frame(frame, bg='#2b2b2b')
    button_frame.pack(fill=tk.X)

    apply_button = tk.Button(button_frame, text="Применить", command=apply_hotkey,
                             bg='#0d7377', fg='#ffffff', font=("Arial", 10, "bold"),
                             relief=tk.FLAT, padx=20, pady=8, cursor='hand2')
    apply_button.pack(side=tk.LEFT, padx=(0, 10))

    cancel_button = tk.Button(button_frame, text="Отмена", command=hotkey_window.destroy,
                              bg='#3c3c3c', fg='#ffffff', font=("Arial", 10),
                              relief=tk.FLAT, padx=20, pady=8, cursor='hand2')
    cancel_button.pack(side=tk.LEFT)


def select_icon():
    """Позволяет выбрать иконку из локальной папки"""
    global icon_path, tray_icon

    file_path = filedialog.askopenfilename(
        title="Выберите иконку",
        filetypes=[("Image files", "*.png *.ico *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
    )

    if file_path:
        icon_path = file_path
        # Сохраняем путь к иконке
        save_config()

        if status_text:
            status_text.set(f"Иконка изменена: {os.path.basename(file_path)}")

        # Пересоздаём иконку в трее
        if tray_icon:
            tray_icon.stop()
            create_tray_icon()


def create_default_icon():
    """Создаёт дефолтную иконку, если не выбрана пользовательская"""
    # Создаём простую иконку 64x64
    width = 64
    height = 64
    image = Image.new('RGB', (width, height), color='#0d7377')
    dc = ImageDraw.Draw(image)

    # Рисуем буквы "RU/EN"
    dc.rectangle([2, 2, width - 2, height - 2], outline='#ffffff', width=2)
    dc.text((width // 2 - 10, height // 2 - 8), "RU", fill='#ffffff')
    dc.text((width // 2 - 10, height // 2 + 2), "EN", fill='#ffffff')

    return image


def create_tray_icon():
    """Создаёт иконку в системном трее"""
    global tray_icon

    try:
        # Загружаем иконку
        if icon_path and os.path.exists(icon_path):
            icon_image = Image.open(icon_path)
        else:
            icon_image = create_default_icon()

        # Создаём меню
        menu = pystray.Menu(
            pystray.MenuItem("Показать окно", show_window),
            pystray.MenuItem("Вкл/Выкл горячие клавиши", toggle_hotkey),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", exit_program)
        )

        # Создаём иконку
        tray_icon = pystray.Icon("keyboard_converter", icon_image, "Layza", menu)

        # Запускаем иконку в отдельном потоке
        tray_thread = threading.Thread(target=tray_icon.run, daemon=True)
        tray_thread.start()

    except Exception as e:
        print(f"Ошибка при создании иконки в трее: {e}")


def show_window():
    """Показывает главное окно"""
    if root:
        root.deiconify()
        root.attributes('-topmost', True)
        root.after(100, lambda: root.attributes('-topmost', False))


def create_gui():
    """Создаёт простой графический интерфейс"""
    global status_text, root

    root = tk.Tk()
    root.title("Layza")
    root.geometry("452x523")

    # Тёмная тема
    root.configure(bg='#2b2b2b')

    # Добавляем иконку в трей при запуске
    create_tray_icon()

    # Создаём фрейм для содержимого
    main_frame = tk.Frame(root, bg='#2b2b2b', padx=20, pady=20)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Заголовок
    title_label = tk.Label(main_frame, text="Layza. Конвертер раскладки русский-английский",
                           font=("Arial", 13, "bold"), bg='#2b2b2b', fg='#0d7377')
    title_label.pack(pady=(0, 20))

    # Инструкции
    instructions = f"""1. Выделите текст в любом приложении
2. Нажмите {current_hotkey}
3. Выделенный текст будет преобразован
   между русской и английской раскладками"""

    instructions_frame = tk.Frame(main_frame, bg='#3c3c3c', relief=tk.FLAT, bd=1)
    instructions_frame.pack(fill=tk.X, pady=(0, 20))

    instructions_label = tk.Label(instructions_frame, text=instructions,
                                  justify=tk.LEFT, bg='#3c3c3c', fg='#e0e0e0',
                                  font=("Arial", 10), padx=15, pady=15)
    instructions_label.pack(anchor=tk.W)

    # Статус
    status_text = tk.StringVar()
    if hotkey_active:
        status_text.set(f"Готов к работе. Горячие клавиши: {current_hotkey}")
    else:
        status_text.set("Горячие клавиши деактивированы")

    status_label = tk.Label(main_frame, textvariable=status_text,
                            bg='#1a1a1a', fg='#32cd32',
                            font=("Arial", 9), relief=tk.FLAT,
                            padx=10, pady=10, anchor=tk.W)
    status_label.pack(fill=tk.X, pady=(0, 20))

    # Кнопки управления
    buttons_frame = tk.Frame(main_frame, bg='#2b2b2b')
    buttons_frame.pack(fill=tk.X, pady=(0, 10))

    # Кнопка включения/выключения горячих клавиш
    toggle_button = tk.Button(buttons_frame, text="Вкл/Выкл горячие клавиши",
                              command=toggle_hotkey, bg='#0d7377', fg='#ffffff',
                              font=("Arial", 10, "bold"), relief=tk.FLAT,
                              padx=15, pady=10, cursor='hand2')
    toggle_button.pack(fill=tk.X, pady=(0, 10))

    # Кнопка смены горячих клавиш
    change_hotkey_button = tk.Button(buttons_frame, text="Сменить горячие клавиши",
                                     command=change_hotkey, bg='#3c3c3c', fg='#ffffff',
                                     font=("Arial", 10), relief=tk.FLAT,
                                     padx=15, pady=10, cursor='hand2')
    change_hotkey_button.pack(fill=tk.X, pady=(0, 10))

    # Кнопка выбора иконки
    icon_button = tk.Button(buttons_frame, text="Выбрать иконку для трея",
                            command=select_icon, bg='#3c3c3c', fg='#ffffff',
                            font=("Arial", 10), relief=tk.FLAT,
                            padx=15, pady=10, cursor='hand2')
    icon_button.pack(fill=tk.X, pady=(0, 10))

    # Кнопка выхода
    exit_button = tk.Button(buttons_frame, text="Выход",
                            command=exit_program, bg='#8b0000', fg='#ffffff',
                            font=("Arial", 10, "bold"), relief=tk.FLAT,
                            padx=15, pady=10, cursor='hand2')
    exit_button.pack(fill=tk.X)

    # Обработка закрытия окна
    root.protocol("WM_DELETE_WINDOW", minimize_to_tray)

    # Запускаем главный цикл обработки событий
    root.mainloop()


def minimize_to_tray():
    """Сворачивает окно в трей"""
    root.withdraw()
    if status_text:
        status_text.set("Программа свёрнута в трей")


def exit_program():
    """Завершает программу"""
    global running
    running = False
    # Сохраняем конфигурацию перед выходом
    save_config()
    if root:
        root.destroy()
    # Отменяем регистрацию горячих клавиш и выходим
    keyboard.unhook_all()


def keyboard_listener():
    """Функция для отслеживания нажатий клавиш в отдельном потоке"""
    keyboard.add_hotkey(current_hotkey, swap_layout)

    # Ждём, пока программа не будет завершена
    while running:
        time.sleep(0.1)


# Запускаем отслеживание клавиатуры в отдельном потоке
keyboard_thread = threading.Thread(target=keyboard_listener)
keyboard_thread.daemon = True
keyboard_thread.start()

# Запускаем графический интерфейс
try:
    create_gui()
except Exception as e:
    print(f"Ошибка при создании GUI: {e}")
finally:
    # Гарантированно освобождаем ресурсы при выходе
    running = False
    keyboard.unhook_all()
