from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand, BotCommandScopeChat
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, CallbackContext, ContextTypes, MessageHandler, filters
import logging
import asyncio
import nest_asyncio
import telegram
import sqlite3
import requests
from io import StringIO
import datetime
import os

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Применяем nest_asyncio для работы с уже запущенным циклом событий
nest_asyncio.apply()

# Конфигурация
TOKEN = 'BOT_TOKEN'
CHANNEL_ID = '@telegram-id'  # ID канала для проверки подписки
ADMIN_PROFILE = 'Admin'  # Имя профиля для связи с поддержкой
ADMIN_CHAT_ID = ['7141098383'] # ID Администратора(-ов) в данном формате
SUBSCRIPTION_CHECK_INTERVAL = 3

# Убедимся, что файлы БД существуют
DB_FILE = 'accounts.db'
USERS_DB_FILE = 'users.db'

# Тексты для разных языков
LANG_TEXTS = {
    'ru': {
        'start': 'Выберите язык | Choose your language:',
        'choose_language': 'Вы выбрали русский язык.',
        'subscription_prompt': '📢 Подпишитесь на наш канал, затем нажмите «Я подписался»!',
        'check_subscription': '⚠ Вы отписались от канала. Пожалуйста, подпишитесь снова:',
        'menu_welcome': '🎉 Добро пожаловать в главное меню!',
        'subscribe_button': '✅ Подписаться',
        'subscribed_button': '🔄 Я подписался',
        'support_button': '💬 Поддержка',
        'reviews_button': '⭐ Отзывы',
        'reviews_text': 'Ознакомьтесь с отзывами наших клиентов!',
        'support_link_button': '📩 Связаться с поддержкой',
        'buy_button': '🛒 Купить',
        'no_accounts': '🚫 Аккаунты с выбранными параметрами временно отсутствуют. Мы обязательно сообщим вам, когда они снова появятся в наличии!',
        'profile_button': '👤 Профиль',
        'faq_button': '❓ FAQ',
        'back_button': '🔙 Назад',
        'choose_year': '📅 Выберите год создания аккаунта:',
        'choose_followers': '👥 Выберите количество подписчиков:',
        'choose_quantity': 'Введите количество аккаунтов, которое вы хотите приобрести.\n\nДоступно аккаунтов: {available}',
        'invalid_quantity': '❌ Некорректное количество. Пожалуйста, введите число больше 0.',
        'choose_payment_method': '💳 Выберите способ оплаты:',
        'payment_info': '💳 **Оплата**\n\nЦена за {count} аккаунт(ов): {price} руб.\n\nСпособ оплаты: {payment_method}\n\n1. Перейдите по ссылке для оплаты: {payment_link}\n2. После оплаты отправьте скриншот чека в этот чат.\n\n❗️ Пожалуйста, убедитесь, что скриншот четкий и содержит все необходимые данные.',
        'menu_button': '🔙 В главное меню',
        'selected_quantity': 'Выбрано',
        'total_price': 'Итоговая цена',
        'purchase_success': '✅ Покупка успешно оформлена!',
        'price': '💳 Цена: {price} руб.',
        'leave_review_button': '⭐ Оставить отзыв',
        'thank_you_purchase': '🙏 **Спасибо за покупку!**\n\nЕсли у вас есть что сказать о нашем сервисе, пожалуйста, оставьте отзыв.',
        'payment_prompt': '💸 Для оплаты перейдите по ссылке: {payment_link}',
        'mass_purchase': '📦 Вы приобрели {count} аккаунтов. Файл с аккаунтами прикреплен ниже.',
        'profile_info': '👤 **Ваш профиль**\n\nID: `{user_id}`\nИмя: {name}\nЯзык: {lang}\nДата регистрации: {reg_date}\nКоличество покупок: {purchases}\n\nСпасибо за использование нашего сервиса! 🙏',
        'faq_content': '❓ **Часто задаваемые вопросы**\n\n1️⃣ **Как купить аккаунт?**\nНажмите кнопку "Купить", выберите год создания и количество подписчиков.\n\n2️⃣ **Гарантии на аккаунты?**\nМы предоставляем гарантию на все аккаунты в течение 24 часов с момента покупки.\n\n3️⃣ **Что делать, если аккаунт не работает?**\nОбратитесь в службу поддержки через кнопку "Поддержка".\n\n4️⃣ **Какие способы оплаты вы принимаете?**\nМы принимаем оплату через банковские карты и электронные кошельки.',
        'admin_help': '**Команды администратора:**\n/update - Обновить базу данных аккаунтов\n/stats - Статистика бота\n/broadcast - Отправить сообщение всем пользователям\n/addaccount - Добавить аккаунт вручную',
        'stats': '📊 **Статистика бота**\n\nВсего пользователей: {total_users}\nАктивных за 24 часа: {active_users}\nВсего аккаунтов в базе: {total_accounts}\nПродано аккаунтов: {sold_accounts}\nВыручка: {revenue} руб.',
        'broadcast_prompt': 'Введите сообщение для рассылки всем пользователям:',
        'broadcast_sent': '✅ Рассылка отправлена {count} пользователям!',
        'account_added': '✅ Аккаунт успешно добавлен в базу данных!',
        'add_account_format': 'Пожалуйста, отправьте данные аккаунта в формате:\nлогин:пароль:email:email_password:год:цена:подписчики',
    },
    'en': {
        'start': 'Choose your language:',
        'choose_language': 'You have chosen English.',
        'subscription_prompt': '📢 Subscribe to our channel, then click "I have subscribed"!',
        'check_subscription': '⚠ You have unsubscribed from the channel. Please subscribe again:',
        'menu_welcome': '🎉 Welcome to the main menu!',
        'subscribe_button': '✅ Subscribe',
        'subscribed_button': '🔄 I have subscribed',
        'support_button': '💬 Support',
        'reviews_button': '⭐ Reviews',
        'reviews_text': 'Check out reviews from our clients!',
        'support_link_button': '📩 Contact support',
        'buy_button': '🛒 Buy',
        'no_accounts': '🚫 Accounts with the selected parameters are temporarily out of stock. We will notify you as soon as they become available again!',
        'profile_button': '👤 Profile',
        'faq_button': '❓ FAQ',
        'back_button': '🔙 Back',
        'choose_year': '📅 Choose the account creation year:',
        'choose_followers': '👥 Choose the number of followers:',
        'choose_quantity': 'Enter the number of accounts you want to purchase.\n\nAvailable accounts: {available}',
        'invalid_quantity': '❌ Invalid quantity. Please enter a number greater than 0.',
        'choose_payment_method': '💳 Choose the payment method:',
        'payment_info': '💳 **Payment**\n\nPrice for {count} account(s): {price} RUB\n\nPayment method: {payment_method}\n\n1. Follow this link to make the payment: {payment_link}\n2. After payment, send a screenshot of the receipt in this chat.\n\n❗️ Please make sure the screenshot is clear and contains all the necessary information.',
        'menu_button': '🔙 Back to Main Menu',
        'selected_quantity': 'Selected',
        'total_price': 'Total price',
        'purchase_success': '✅ Purchase successful!',
        'price': '💳 Price: {price} RUB.',
        'leave_review_button': '⭐ Leave a Review',
        'thank_you_purchase': '🙏 **Thank you for your purchase!**\n\nIf you have anything to say about our service, please leave a review.',
        'payment_prompt': '💸 For payment, follow the link: {payment_link}',
        'mass_purchase': '📦 You have purchased {count} accounts. The file with accounts is attached below.',
        'profile_info': '👤 **Your Profile**\n\nID: `{user_id}`\nName: {name}\nLanguage: {lang}\nRegistration date: {reg_date}\nPurchases: {purchases}\n\nThank you for using our service! 🙏',
        'faq_content': '❓ **Frequently Asked Questions**\n\n1️⃣ **How to buy an account?**\nClick the "Buy" button, select the creation year and number of followers.\n\n2️⃣ **Guarantees for accounts?**\nWe provide a 24-hour guarantee for all accounts from the moment of purchase.\n\n3️⃣ **What to do if the account doesn\'t work?**\nContact support through the "Support" button.\n\n4️⃣ **What payment methods do you accept?**\nWe accept payments via bank cards and e-wallets.',
        'admin_help': '**Admin Commands:**\n/update - Update accounts database\n/stats - Bot statistics\n/broadcast - Send message to all users\n/addaccount - Add account manually',
        'stats': '📊 **Bot Statistics**\n\nTotal users: {total_users}\nActive in 24 hours: {active_users}\nTotal accounts in database: {total_accounts}\nSold accounts: {sold_accounts}\nRevenue: {revenue} руб.',
        'broadcast_prompt': 'Enter a message to send to all users:',
        'broadcast_sent': '✅ Broadcast sent to {count} users!',
        'account_added': '✅ Account successfully added to the database!',
        'add_account_format': 'Please send account data in the format:\nlogin:password:email:email_password:year:price:followers',
    }
}

PAYMENT_METHODS = {
    'lolzteam': {'name': 'LOLZTEAM 💸', 'link': 'https://lzt.market/balance/transfer'},
    'binance': {'name': 'Binance 💎', 'link': '0000000'},
    'mir': {'name': 'Карта МИР 💳', 'link': 'card_mir'},
    'yoomoney': {'name': 'Карта ЮMoney 💳', 'link': 'card_yoomoney'}
}


# Текст описания аккаунтов для разных языков
ACCOUNT_DESCRIPTIONS = {
    'ru': {
        'title': '📱 Аккаунты Instagram ({year})',
        'short_description': 'Аккаунты Instagram {year} года | Подписчики: {followers} | Страна: Микс',
        'full_description': """📱 **Аккаунты Instagram {year} года**

💰 **Цена**: {price} ₽

📋 **Характеристики**:
• Год создания: {year}
• Подписчики: {followers}
• Страна: Микс
• Полный доступ к почте

📝 **Описание**:
Качественные аккаунты Instagram, подходящие для различных целей.
Отлично подойдут для личного использования, продвижения контента или коммерческих целей.

⚠️ По всем вопросам обращайтесь в поддержку!"""
    },
    'en': {
        'title': '📱 Instagram Accounts ({year})',
        'short_description': 'Instagram Accounts {year} | Followers: {followers} | Country: Mixed',
        'full_description': """📱 **Instagram Accounts from {year}**

💰 **Price**: {price} ₽

📋 **Specifications**:
• Creation year: {year}
• Followers: {followers}
• Country: Mixed
• Full email access

📝 **Description**:
Quality Instagram accounts suitable for various purposes.
Perfect for personal use, content promotion, or commercial purposes.

⚠️ For any questions, please contact support!"""
    }
}


# Инициализация базы данных аккаунтов
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            email_password TEXT NOT NULL,
            year INTEGER NOT NULL,
            followers_min INTEGER NOT NULL,
            followers_max INTEGER NOT NULL,
            price INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица проданных аккаунтов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sold_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER,
            user_id INTEGER,
            price INTEGER,
            sold_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (account_id) REFERENCES accounts (id)
        )
    ''')
    conn.commit()
    conn.close()
    
    # Инициализация базы данных пользователей
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            language TEXT DEFAULT 'ru',
            is_subscribed INTEGER DEFAULT 0,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Добавление или обновление пользователя
def update_user(user_id, username, first_name, last_name, language=None):
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    
    # Проверяем, существует ли пользователь
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    
    if user:
        # Обновляем последнюю активность
        cursor.execute('''
            UPDATE users 
            SET last_activity = CURRENT_TIMESTAMP,
                username = ?,
                language = COALESCE(?, language)
            WHERE id = ?
        ''', (username, language, user_id))
    else:
        # Добавляем нового пользователя
        cursor.execute('''
            INSERT INTO users (id, username, first_name, last_name, language)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, language or 'ru'))
    
    conn.commit()
    conn.close()

# Получение информации о пользователе
def get_user_info(user_id):
    """
    Получение информации о пользователе из базы данных.
    
    :param user_id: ID пользователя
    :return: Словарь с информацией о пользователе или None, если пользователь не найден
    """
    try:
        conn = sqlite3.connect(USERS_DB_FILE)
        cursor = conn.cursor()
        
        # Проверяем, существует ли таблица users
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            # Если таблицы нет, инициализируем БД
            logger.warning(f"Таблица users не найдена. Инициализация БД...")
            init_db()
        
        # Получаем данные пользователя
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            logger.warning(f"Пользователь с ID {user_id} не найден в БД")
            return None
        
        # Получаем количество покупок
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            
            # Проверяем, существует ли таблица sold_accounts
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sold_accounts'")
            if not cursor.fetchone():
                # Если таблицы нет, возвращаем 0 покупок
                purchases = 0
            else:
                cursor.execute('SELECT COUNT(*) FROM sold_accounts WHERE user_id = ?', (user_id,))
                row = cursor.fetchone()
                purchases = row[0] if row else 0
                
            conn.close()
        except Exception as e:
            logger.error(f"Ошибка при получении количества покупок: {e}")
            purchases = 0
        
        return {
            'id': user[0],
            'username': user[1],
            'first_name': user[2],
            'last_name': user[3],
            'language': user[4],
            'is_subscribed': bool(user[5]),
            'registered_at': user[6],
            'last_activity': user[7],
            'purchases': purchases
        }
    except Exception as e:
        logger.error(f"Ошибка при получении информации о пользователе {user_id}: {e}")
        return None

def is_admin(user_id):
    """Проверяет, является ли пользователь администратором"""
    return str(user_id) in ADMIN_CHAT_ID

# Получение статистики бота
def get_bot_stats():
    # Пользователи
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    
    # Активные пользователи за 24 часа
    cursor.execute('SELECT COUNT(*) FROM users WHERE last_activity > datetime("now", "-1 day")')
    active_users = cursor.fetchone()[0]
    conn.close()
    
    # Аккаунты
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM accounts')
    total_accounts = cursor.fetchone()[0]
    
    # Проданные аккаунты
    cursor.execute('SELECT COUNT(*), SUM(price) FROM sold_accounts')
    sold_data = cursor.fetchone()
    sold_accounts = sold_data[0] or 0
    revenue = sold_data[1] or 0
    conn.close()
    
    return {
        'total_users': total_users,
        'active_users': active_users,
        'total_accounts': total_accounts,
        'sold_accounts': sold_accounts,
        'revenue': revenue
    }

# Обновление статуса подписки пользователя
def update_subscription_status(user_id, is_subscribed):
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET is_subscribed = ? WHERE id = ?', (1 if is_subscribed else 0, user_id))
    conn.commit()
    conn.close()

# Добавление аккаунта в таблицу проданных
def add_to_sold_accounts(account_id, user_id, price):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sold_accounts (account_id, user_id, price)
        VALUES (?, ?, ?)
    ''', (account_id, user_id, price))
    conn.commit()
    conn.close()

# Добавление аккаунтов в базу данных
def add_accounts_from_file(filename):
    if not os.path.exists(filename):
        logger.error(f"Файл {filename} не найден")
        return False
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    added_count = 0
    
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            for line in file:
                parts = line.strip().split(':')
                if len(parts) >= 7:  # Проверяем, что строка содержит минимум 7 полей
                    login, password, email, email_password, year, price, followers = parts[:7]
                    
                    # Определяем диапазон подписчиков
                    if followers.endswith('+'):
                        followers_min = int(followers[:-1])
                        followers_max = followers_min + 50
                    else:
                        try:
                            # Если в формате "мин-макс"
                            if '-' in followers:
                                followers_min, followers_max = map(int, followers.split('-'))
                            else:
                                followers_min = 0
                                followers_max = int(followers)
                        except ValueError:
                            followers_min = 0
                            followers_max = 50
                    
                    try:
                        cursor.execute('''
                            INSERT INTO accounts (login, password, email, email_password, year, followers_min, followers_max, price)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (login, password, email, email_password, int(year), followers_min, followers_max, int(price)))
                        added_count += 1
                    except sqlite3.IntegrityError:
                        logger.warning(f"Аккаунт {login} уже существует в базе данных.")
                    except Exception as e:
                        logger.error(f"Ошибка при добавлении аккаунта {login}: {e}")
        
        conn.commit()
        logger.info(f"Добавлено {added_count} аккаунтов из файла {filename}")
        return added_count
    except Exception as e:
        logger.error(f"Ошибка при чтении файла {filename}: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

# Добавление одного аккаунта
def add_account(login, password, email, email_password, year, price, followers):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Определяем диапазон подписчиков
        if followers.endswith('+'):
            followers_min = int(followers[:-1])
            followers_max = followers_min + 50
        else:
            try:
                # Если в формате "мин-макс"
                if '-' in followers:
                    followers_min, followers_max = map(int, followers.split('-'))
                else:
                    followers_min = 0
                    followers_max = int(followers)
            except ValueError:
                followers_min = 0
                followers_max = 50
        
        cursor.execute('''
            INSERT INTO accounts (login, password, email, email_password, year, followers_min, followers_max, price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (login, password, email, email_password, int(year), followers_min, followers_max, int(price)))
        
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении аккаунта {login}: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

# Получение всех пользователей для рассылки
def get_all_users():
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM users')
    users = [row[0] for row in cursor.fetchall()]
    conn.close()
    logger.info(f"Получено {len(users)} пользователей из базы данных")
    return users

def get_available_accounts(year, followers_min, followers_max):
    """
    Возвращает количество доступных аккаунтов по заданным параметрам.
    
    :param year: Год создания аккаунта.
    :param followers_min: Минимальное количество подписчиков.
    :param followers_max: Максимальное количество подписчиков.
    :return: Количество доступных аккаунтов.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Очищаем устаревшие блокировки для более точного подсчета
        cursor.execute('''
            DELETE FROM locked_accounts
            WHERE locked_at < datetime('now', '-1 hour')
        ''')
        
        # Выполняем запрос к базе данных для подсчета доступных аккаунтов
        # с учетом уже заблокированных
        cursor.execute('''
            SELECT COUNT(*) 
            FROM accounts 
            WHERE year = ? 
              AND followers_min >= ? 
              AND followers_max <= ?
              AND id NOT IN (SELECT account_id FROM sold_accounts)
              AND id NOT IN (SELECT account_id FROM locked_accounts)
        ''', (year, followers_min, followers_max))
        
        result = cursor.fetchone()
        conn.commit()
        return result[0] if result else 0
    except Exception as e:
        logger.error(f"Ошибка при подсчете доступных аккаунтов: {e}")
        return 0
    finally:
        conn.close()

# Получение доступных годов из базы данных
def get_available_years():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT year FROM accounts ORDER BY year DESC')
    years = [row[0] for row in cursor.fetchall()]
    conn.close()
    return years

# Получение доступных диапазонов подписчиков для года
def get_available_followers(year):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT DISTINCT followers_min, followers_max FROM accounts 
        WHERE year = ? 
        ORDER BY followers_min
    ''', (year,))
    followers = cursor.fetchall()
    conn.close()
    return followers

# Получение цены аккаунта
def get_account_price(year, followers_min, followers_max):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT price FROM accounts 
        WHERE year = ? AND followers_min = ? AND followers_max = ?
        LIMIT 1
    ''', (year, followers_min, followers_max))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result[0]
    return 0

def get_accounts_for_purchase(year, followers_min, followers_max, limit=10, user_id=None):
    """
    Получение аккаунтов для покупки с учетом уже заблокированных аккаунтов.
    
    :param year: Год создания аккаунта
    :param followers_min: Минимальное количество подписчиков
    :param followers_max: Максимальное количество подписчиков
    :param limit: Максимальное количество аккаунтов для возврата
    :param user_id: ID пользователя для блокировки аккаунтов (если указан)
    :return: Список доступных аккаунтов и список их ID
    """
    conn = sqlite3.connect(DB_FILE)
    
    try:
        # Используем изоляцию транзакций для предотвращения race condition
        conn.isolation_level = 'EXCLUSIVE'
        cursor = conn.cursor()
        
        # Создаем таблицу locked_accounts, если она не существует
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS locked_accounts (
                account_id INTEGER PRIMARY KEY,
                user_id INTEGER,
                locked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Сначала очистим устаревшие блокировки
        cursor.execute('''
            DELETE FROM locked_accounts
            WHERE locked_at < datetime('now', '-1 hour')
        ''')
        
        # Получаем аккаунты, которые соответствуют критериям, не проданы и не заблокированы
        cursor.execute('''
            SELECT * FROM accounts 
            WHERE year = ? AND followers_min >= ? AND followers_max <= ?
              AND id NOT IN (SELECT account_id FROM sold_accounts)
              AND id NOT IN (SELECT account_id FROM locked_accounts)
            LIMIT ?
        ''', (year, followers_min, followers_max, limit))
        
        accounts = cursor.fetchall()
        
        # Если пользователь указан и аккаунты найдены, блокируем их сразу
        if user_id is not None and accounts:
            account_ids = [account[0] for account in accounts]
            
            # Блокируем аккаунты прямо здесь, в рамках той же транзакции
            for account_id in account_ids:
                cursor.execute('''
                    INSERT INTO locked_accounts (account_id, user_id, locked_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                ''', (int(account_id), int(user_id)))  # Убедимся, что передаем int, а не tuple
            
            # Фиксируем транзакцию
            conn.commit()
            
            logger.info(f"Заблокировано {len(account_ids)} аккаунтов для пользователя {user_id}")
            return accounts, account_ids
        
        # Если user_id не указан, просто возвращаем список аккаунтов
        return accounts, [account[0] for account in accounts]
        
    except Exception as e:
        logger.error(f"Ошибка при получении аккаунтов для покупки: {e}")
        conn.rollback()
        return [], []
    finally:
        conn.close()

# Удаление аккаунтов из базы данных
def delete_accounts(account_ids):
    if not account_ids:
        return
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    placeholders = ','.join(['?' for _ in account_ids])
    cursor.execute(f'DELETE FROM accounts WHERE id IN ({placeholders})', account_ids)
    conn.commit()
    conn.close()

def generate_payment_info(payment_id, total_price, quantity, lang):
    """Функция для генерации информации об оплате"""
    payment_method = PAYMENT_METHODS[payment_id]['name']
    payment_link = PAYMENT_METHODS[payment_id]['link']
    
    return LANG_TEXTS[lang]['payment_info'].format(
        count=quantity,
        price=total_price,
        payment_method=payment_method,
        payment_link=payment_link
    )

# Обработчики команд и колбэков
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    try:
        # Проверяем, есть ли пользователь в базе данных
        user_info = get_user_info(user.id)
        
        if user_info:
            # Если пользователь уже есть в базе данных, используем его сохраненный язык
            context.user_data['lang'] = user_info.get('language', 'ru')
            
            # Обновляем информацию о пользователе в базе данных, сохраняя текущий язык
            update_user(user.id, user.username, user.first_name, user.last_name)
            
            # Проверяем, подписан ли пользователь на канал
            if user_info.get('is_subscribed'):
                # Если пользователь уже подписан, показываем главное меню
                keyboard = [
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['buy_button'], callback_data='buy')],
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['profile_button'], callback_data='profile')],
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['reviews_button'], callback_data='reviews')],
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['faq_button'], callback_data='faq')],
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['support_button'], callback_data='support')]
                ]
                
                await update.message.reply_text(
                    LANG_TEXTS[context.user_data['lang']]['menu_welcome'],
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                
                # Если пользователь админ, показываем команды админа
                if str(user.id) in ADMIN_CHAT_ID:
                    await update.message.reply_text(
                        LANG_TEXTS[context.user_data['lang']]['admin_help'],
                        parse_mode='Markdown'
                    )
                return
        else:
            # Если пользователя нет в базе данных, устанавливаем язык по умолчанию
            context.user_data['lang'] = 'ru'  # Язык по умолчанию — русский
            
            # Добавляем пользователя в базу данных
            update_user(user.id, user.username, user.first_name, user.last_name)
        
        # Если мы дошли до этой точки, значит пользователь либо новый, либо не подписан
        # Отображаем меню выбора языка
        keyboard = [
            [InlineKeyboardButton("🇷🇺 Русский", callback_data='lang_ru')],
            [InlineKeyboardButton("🇬🇧 English", callback_data='lang_en')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            LANG_TEXTS[context.user_data['lang']]['start'],
            reply_markup=reply_markup
        )
        
        # Если пользователь админ и новый, показываем команды админа
        if str(user.id) in ADMIN_CHAT_ID and not user_info:
            await update.message.reply_text(
                LANG_TEXTS[context.user_data['lang']]['admin_help'],
                parse_mode='Markdown'
            )
            
    except Exception as e:
        logger.error(f"Ошибка в функции start: {e}")
        # В случае ошибки, показываем стандартное меню выбора языка
        keyboard = [
            [InlineKeyboardButton("🇷🇺 Русский", callback_data='lang_ru')],
            [InlineKeyboardButton("🇬🇧 English", callback_data='lang_en')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "Выберите язык | Choose your language:",
            reply_markup=reply_markup
        )

def cleanup_expired_locks(hours=1):
    """
    Очищает блокировки аккаунтов, которые были заблокированы более указанного количества часов назад.
    
    :param hours: Количество часов, после которых блокировка считается устаревшей
    :return: Количество разблокированных аккаунтов
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Создаем таблицу locked_accounts, если она не существует
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS locked_accounts (
                account_id INTEGER PRIMARY KEY,
                user_id INTEGER,
                locked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Получаем устаревшие блокировки
        cursor.execute(f'''
            SELECT account_id FROM locked_accounts
            WHERE locked_at < datetime('now', '-{hours} hour')
        ''')
        
        expired_locks = [row[0] for row in cursor.fetchall()]
        
        if expired_locks:
            # Удаляем устаревшие блокировки
            placeholders = ','.join(['?' for _ in expired_locks])
            cursor.execute(f'DELETE FROM locked_accounts WHERE account_id IN ({placeholders})', expired_locks)
            conn.commit()
            
            logger.info(f"Очищено {len(expired_locks)} устаревших блокировок аккаунтов")
            return len(expired_locks)
        
        return 0
    except Exception as e:
        logger.error(f"Ошибка при очистке устаревших блокировок: {e}")
        conn.rollback()
        return 0
    finally:
        conn.close()

async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    lang = 'ru' if 'ru' in query.data else 'en'
    context.user_data['lang'] = lang
    
    # Обновляем язык пользователя в базе данных
    update_user(user.id, user.username, user.first_name, user.last_name, language=lang)
    
    # Используем один и тот же ключ для обоих языков
    text = LANG_TEXTS[lang]['choose_language']
    await query.message.reply_text(text)
    await prompt_subscription(update, context)

async def prompt_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    channel_link = f"https://t.me/{CHANNEL_ID.lstrip('@')}"
    
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['subscribe_button'], url=channel_link)],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['subscribed_button'], callback_data='check_subscription')]
    ]
    await query.message.reply_text(
        LANG_TEXTS[context.user_data['lang']]['subscription_prompt'],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def check_user_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик нажатия на кнопку проверки подписки.
    """
    user_id = update.effective_user.id
    query = update.callback_query
    logger.info(f"Пользователь {user_id} нажал на кнопку проверки подписки.")

    # Устанавливаем язык по умолчанию, если он не задан
    if 'lang' not in context.user_data:
        context.user_data['lang'] = 'ru'  # Язык по умолчанию — русский
        logger.info(f"Установлен язык по умолчанию: {context.user_data['lang']}")

    try:
        # Проверяем, является ли пользователь администратором
        if str(user_id) in ADMIN_CHAT_ID:
            logger.info(f"Администратор {user_id} автоматически считается подписанным.")
            update_subscription_status(user_id, True)
            await query.answer("Вы администратор, доступ разрешен!")
            await show_main_menu(query, context)
            return True

        # Получаем информацию о статусе пользователя в канале с увеличенным таймаутом
        try:
            chat_member = await context.bot.get_chat_member(CHANNEL_ID, user_id, read_timeout=20)
            status = chat_member.status
            logger.info(f"Статус пользователя {user_id}: {status}")
        except telegram.error.TimedOut:
            logger.warning(f"Таймаут при проверке подписки пользователя {user_id}")
            # В случае таймаута считаем, что пользователь подписан, чтобы не блокировать работу
            await query.answer("Не удалось проверить подписку из-за проблем с сетью. Пожалуйста, повторите позже.")
            return True
        except Exception as e:
            logger.error(f"Ошибка при получении статуса пользователя {user_id}: {e}")
            await query.answer("Произошла ошибка при проверке подписки.")
            return True

        # Проверяем, подписан ли пользователь
        if status in ["member", "administrator", "creator"]:
            logger.info(f"Пользователь {user_id} подписан на канал.")
            update_subscription_status(user_id, True)
            await query.answer("Вы подписаны на канал!")  # Уведомление пользователя

            # Показываем главное меню
            logger.info(f"Переход к главному меню для пользователя {user_id}.")
            await show_main_menu(query, context)
            return True
        else:
            # Пользователь не подписан, отправляем напоминание
            logger.info(f"Пользователь {user_id} не подписан на канал.")
            channel_link = f"https://t.me/{CHANNEL_ID.lstrip('@')}"
            keyboard = [
                [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['subscribe_button'], url=channel_link)],
                [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['subscribed_button'], callback_data='check_subscription')]
            ]
            if query.message:
                try:
                    await query.edit_message_text(
                        LANG_TEXTS[context.user_data['lang']]['check_subscription'],
                        reply_markup=InlineKeyboardMarkup(keyboard)
                    )
                except Exception as e:
                    logger.error(f"Ошибка при редактировании сообщения для пользователя {user_id}: {e}")
                    # Если не удалось отредактировать сообщение, отправляем новое
                    await query.message.reply_text(
                        LANG_TEXTS[context.user_data['lang']]['check_subscription'],
                        reply_markup=InlineKeyboardMarkup(keyboard)
                    )
            else:
                logger.error("Не удалось найти сообщение для редактирования.")
                # Отправляем ответ в callback, чтобы пользователь знал, что его запрос обработан
                await query.answer("Пожалуйста, подпишитесь на канал.")
            
            return False

    except Exception as e:
        # Логируем ошибку
        logger.error(f"Ошибка при проверке подписки: {e}")
        try:
            await query.answer("Произошла ошибка при проверке подписки. Попробуйте позже.")
        except Exception as e2:
            logger.error(f"Не удалось отправить ответ в callback: {e2}")
        return False
    
async def show_main_menu(query, context: ContextTypes.DEFAULT_TYPE):
    # Проверяем, установлен ли язык, и если нет, устанавливаем по умолчанию
    if 'lang' not in context.user_data:
        context.user_data['lang'] = 'ru'  # Устанавливаем русский язык по умолчанию
    
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['buy_button'], callback_data='buy')],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['profile_button'], callback_data='profile')],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['reviews_button'], callback_data='reviews')],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['faq_button'], callback_data='faq')],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['support_button'], callback_data='support')]
    ]
    
    try:
        # Пробуем редактировать текущее сообщение
        await query.message.edit_text(
            LANG_TEXTS[context.user_data['lang']]['menu_welcome'],
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    except telegram.error.BadRequest as e:
        if "There is no text in the message to edit" in str(e):
            # Если сообщение не содержит текста, отправляем новое сообщение
            await query.message.reply_text(
                LANG_TEXTS[context.user_data['lang']]['menu_welcome'],
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            # Передаем другие ошибки BadRequest дальше
            raise

async def handle_reviews(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    lang = context.user_data.get('lang', 'ru')
    
    # Определяем тексты кнопок на разных языках
    reviews_button_texts = {
        'ru': "👍 Перейти к отзывам",
        'en': "👍 Go to reviews"
    }
    
    # Создаем клавиатуру с локализованными кнопками
    keyboard = [
        [InlineKeyboardButton(reviews_button_texts.get(lang, reviews_button_texts['ru']), url="https://t.me/otzivi_instsellera")],
        [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='back_to_menu')]
    ]
    
    # Отправляем текст с поддержкой Markdown
    try:
        await query.message.edit_text(
            LANG_TEXTS[lang]['reviews_text'],
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'  # Добавляем поддержку Markdown
        )
    except Exception as e:
        # В случае ошибки при редактировании, отправляем новое сообщение
        logger.error(f"Ошибка при редактировании сообщения с отзывами: {e}")
        await query.message.reply_text(
            LANG_TEXTS[lang]['reviews_text'],
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'  # Добавляем поддержку Markdown
        )

# Вспомогательная функция для получения языка
def get_user_language(context):
    if 'lang' not in context.user_data:
        context.user_data['lang'] = 'ru'  # Язык по умолчанию
    return context.user_data['lang']

async def handle_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Получаем данные пользователя
    user = update.effective_user
    
    # Проверяем, является ли пользователь администратором (они могут обойти проверку подписки)
    is_user_admin = str(user.id) in ADMIN_CHAT_ID
    
    # Проверяем подписку только для обычных пользователей
    if not is_user_admin:
        try:
            # Проверяем статус подписки напрямую
            chat_member = await context.bot.get_chat_member(CHANNEL_ID, user.id)
            is_subscribed = chat_member.status in ["member", "administrator", "creator"]
            
            if not is_subscribed:
                # Обновляем статус в базе данных
                update_subscription_status(user.id, False)
                
                # Отправляем напоминание о подписке
                channel_link = f"https://t.me/{CHANNEL_ID.lstrip('@')}"
                keyboard = [
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['subscribe_button'], url=channel_link)],
                    [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['subscribed_button'], callback_data='check_subscription')]
                ]
                
                await query.message.edit_text(
                    LANG_TEXTS[context.user_data.get('lang', 'ru')]['check_subscription'],
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                return
            else:
                # Обновляем статус в базе данных
                update_subscription_status(user.id, True)
        except Exception as e:
            logger.error(f"Ошибка при проверке подписки в handle_profile: {e}")
            # Продолжаем выполнение даже в случае ошибки проверки подписки
    
    # Получаем информацию о пользователе из базы данных
    try:
        user_info = get_user_info(user.id)
        
        if not user_info:
            # Если пользователя нет в базе, добавляем его
            update_user(user.id, user.username, user.first_name, user.last_name, context.user_data.get('lang', 'ru'))
            user_info = get_user_info(user.id)
            
            # Дополнительная проверка
            if not user_info:
                logger.error(f"Не удалось получить информацию о пользователе {user.id} даже после добавления")
                await query.message.edit_text(
                    "Произошла ошибка при загрузке профиля. Пожалуйста, попробуйте позже.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['back_button'], callback_data='back_to_menu')]
                    ])
                )
                return
        
        # Формируем информацию о профиле
        name = f"{user_info['first_name'] or ''} {user_info['last_name'] or ''}".strip()
        if user_info['username']:
            name += f" (@{user_info['username']})"
        
        # Устанавливаем язык из данных пользователя, если он есть
        lang = context.user_data.get('lang', user_info['language'] or 'ru')
        context.user_data['lang'] = lang  # Обновляем язык в контексте
        
        profile_text = LANG_TEXTS[lang]['profile_info'].format(
            user_id=user_info['id'],
            name=name,
            lang="Русский" if user_info['language'] == 'ru' else "English",
            reg_date=user_info['registered_at'],
            purchases=user_info['purchases']
        )
        
        keyboard = [
            [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='back_to_menu')]
        ]
        
        await query.message.edit_text(
            profile_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Ошибка при отображении профиля пользователя {user.id}: {e}")
        # Отправляем сообщение об ошибке и кнопку возврата в меню
        await query.message.edit_text(
            "Произошла ошибка при загрузке профиля. Пожалуйста, попробуйте позже.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['back_button'], callback_data='back_to_menu')]
            ])
        )

async def handle_faq(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['back_button'], callback_data='back_to_menu')]
    ]
    
    await query.message.edit_text(
        LANG_TEXTS[context.user_data['lang']]['faq_content'],
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def handle_back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    await show_main_menu(query, context)

async def handle_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['support_link_button'], url=ADMIN_PROFILE)],
        [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['back_button'], callback_data='back_to_menu')]
    ]
    
    await query.message.edit_text(
        'Связь с поддержкой:',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()  # Подтверждаем нажатие кнопки
    logger.info(f"Пользователь {query.from_user.id} нажал на кнопку 'Купить'.")

    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        logger.info(f"Пользователь {query.from_user.id} не подписан на канал. Отправлено напоминание.")
        return

    # Устанавливаем язык по умолчанию, если он не задан
    if 'lang' not in context.user_data:
        context.user_data['lang'] = 'ru'  # Язык по умолчанию — русский
        logger.info(f"Установлен язык по умолчанию: {context.user_data['lang']}")

    # Получаем доступные годы из базы данных
    years = get_available_years()
    
    if not years:
        logger.info("Нет доступных годов для покупки.")
        # Добавляем кнопку возврата в главное меню
        await query.edit_message_text(
            LANG_TEXTS[context.user_data['lang']]['no_accounts'],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return

    # Создаем кнопки для каждого доступного года
    keyboard = []
    for year in years:
        keyboard.append([InlineKeyboardButton(str(year), callback_data=f'year_{year}')])
    
    # Добавляем кнопку возврата в меню
    keyboard.append([InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['back_button'], callback_data='back_to_menu')])
    
    # Редактируем сообщение с выбором года
    logger.info(f"Отображаем выбор года для пользователя {query.from_user.id}.")
    await query.edit_message_text(
        LANG_TEXTS[context.user_data['lang']]['choose_year'],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    year = int(query.data.split('_')[1])
    context.user_data['selected_year'] = year
    
    # Получаем доступные диапазоны подписчиков для выбранного года
    followers_ranges = get_available_followers(year)
    
    if not followers_ranges:
        await query.message.edit_text(LANG_TEXTS[context.user_data['lang']]['no_accounts'])
        return
    
    # Создаем кнопки для каждого диапазона подписчиков
    keyboard = []
    for followers_min, followers_max in followers_ranges:
        display_text = f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}"
        callback_data = f"followers_{followers_min}_{followers_max}"
        keyboard.append([InlineKeyboardButton(display_text, callback_data=callback_data)])
    
    # Добавляем кнопку возврата к выбору года
    keyboard.append([InlineKeyboardButton(LANG_TEXTS[context.user_data['lang']]['back_button'], callback_data='buy')])
    
    await query.message.edit_text(
        LANG_TEXTS[context.user_data['lang']]['choose_followers'],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_followers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик выбора количества подписчиков"""
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    # Проверяем, есть ли нужные ключи в context.user_data
    if 'selected_year' not in context.user_data:
        # Если ключа нет, возвращаем пользователя к начальному шагу выбора года
        await query.message.edit_text(
            LANG_TEXTS[context.user_data.get('lang', 'ru')]['choose_year'],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['back_button'], 
                callback_data='buy')]
            ])
        )
        return
    
    parts = query.data.split('_')
    followers_min = int(parts[1])
    followers_max = int(parts[2])
    
    context.user_data['followers_min'] = followers_min
    context.user_data['followers_max'] = followers_max
    
    # Получаем цену
    year = context.user_data['selected_year']
    price = get_account_price(year, followers_min, followers_max)
    context.user_data['account_price'] = price
    
    # Сохраняем информацию о подписчиках для отображения
    context.user_data['account_followers'] = f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}"
    
    # Получаем доступное количество аккаунтов
    available = get_available_accounts(year, followers_min, followers_max)
    context.user_data['available_accounts'] = available
    
    if available == 0:
        # Добавляем кнопку возврата в главное меню при отсутствии аккаунтов
        await query.message.edit_text(
            LANG_TEXTS[context.user_data.get('lang', 'ru')]['no_accounts'],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return
    
    # Запрашиваем у пользователя количество аккаунтов
    await query.message.edit_text(
        LANG_TEXTS[context.user_data.get('lang', 'ru')]['choose_quantity'].format(available=available),
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(LANG_TEXTS[context.user_data.get('lang', 'ru')]['back_button'], callback_data='buy')]
        ])
    )
    
    # Устанавливаем флаг, что бот ожидает ввода количества
    context.user_data['waiting_for_quantity'] = True

async def handle_quantity_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    
    # Проверяем, ожидаем ли мы ввода количества
    if not context.user_data.get('waiting_for_quantity'):
        return
    
    try:
        quantity = int(text)
        available_accounts = context.user_data.get('available_accounts', 0)
        
        if quantity <= 0:
            raise ValueError("Количество должно быть больше 0.")
        elif quantity > available_accounts:
            raise ValueError(f"Запрошено слишком много аккаунтов. Доступно только {available_accounts}.")
        
        # Сохраняем количество в user_data
        context.user_data['quantity'] = quantity
        context.user_data['waiting_for_quantity'] = False
        
        # Переходим к выбору способа оплаты
        await handle_quantity(update, context)
    except ValueError as e:
        lang = context.user_data.get('lang', 'ru')
        await update.message.reply_text(
            str(e) if str(e) != "int() argument must be a string, a bytes-like object or a number, not 'NoneType'" else LANG_TEXTS[lang]['invalid_quantity'],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data=f'followers_{context.user_data["followers_min"]}_{context.user_data["followers_max"]}')]
            ])
        )

async def handle_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обрабатывает выбор количества товара.
    Может быть вызвана как из callback_query, так и из текстового сообщения.
    """
    # Получаем текущий язык
    lang = context.user_data.get('lang', 'ru')
    
    # Получаем данные о товаре
    year = context.user_data.get('selected_year')
    followers_min = context.user_data.get('followers_min')
    followers_max = context.user_data.get('followers_max')
    quantity = context.user_data.get('quantity', 1)
    
    # Создаем переменную followers
    followers = context.user_data.get('account_followers', 
                f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}")
    
    # Получаем цену и полное описание
    price = context.user_data.get('account_price', get_account_price(year, followers_min, followers_max))
    total_price = price * quantity
    
    # Сохраняем общую цену в user_data
    context.user_data['total_price'] = total_price
    
    # Получаем полное описание товара
    full_description = ACCOUNT_DESCRIPTIONS[lang]['full_description'].format(year=year, followers=followers, price=price)
    
    # Показываем полное описание товара с выделенной итоговой ценой
    product_message = f"{full_description}\n\n"
    product_message += f"🛒 **{LANG_TEXTS[lang]['choose_payment_method']}**\n"
    product_message += f"💼 **{LANG_TEXTS[lang]['selected_quantity']}: {quantity}**\n"
    # Усиливаем выделение итоговой цены
    product_message += f"💰 **ИТОГО К ОПЛАТЕ: {total_price} ₽** ⚠️"
    
    # Создаем клавиатуру выбора способа оплаты
    keyboard = []
    row = []
    counter = 0
    
    for payment_id, payment_info in PAYMENT_METHODS.items():
        row.append(InlineKeyboardButton(payment_info['name'], callback_data=f"payment_{payment_id}"))
        counter += 1
        if counter % 2 == 0:  # 2 кнопки в строке
            keyboard.append(row)
            row = []
    
    if row:  # Добавляем оставшиеся кнопки
        keyboard.append(row)
    
    # Добавляем кнопку возврата
    keyboard.append([InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], 
                     callback_data=f"followers_{context.user_data['followers_min']}_{context.user_data['followers_max']}")])
    
    # Определяем, откуда нас вызвали - из callback или из текстового сообщения
    if update.callback_query:
        # Если это callback_query, редактируем текущее сообщение
        await update.callback_query.edit_message_text(
            product_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    else:
        # Если это обычное сообщение, отправляем новое
        await update.message.reply_text(
            product_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )

async def start_periodic_cleanup(application):
    """
    Запускает периодическую очистку устаревших блокировок аккаунтов
    
    :param application: Объект приложения бота
    """
    async def cleanup_job(context):
        """Задача для периодической очистки блокировок"""
        try:
            count = cleanup_expired_locks()
            if count > 0:
                logger.info(f"Периодическая очистка: разблокировано {count} аккаунтов")
        except Exception as e:
            logger.error(f"Ошибка в периодической очистке блокировок: {e}")
    
    # Запускаем задачу очистки каждые 30 минут
    application.job_queue.run_repeating(cleanup_job, interval=1800, first=10)
    logger.info("Запущена периодическая очистка блокировок аккаунтов")


async def handle_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик выбора способа оплаты"""
    query = update.callback_query
    await query.answer()
    
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    # Проверяем наличие необходимых ключей
    required_keys = ['selected_year', 'followers_min', 'followers_max', 'quantity']
    missing_keys = [key for key in required_keys if key not in context.user_data]
    
    if missing_keys:
        # Если не хватает каких-то ключей, вернуть пользователя в главное меню
        lang = context.user_data.get('lang', 'ru')
        await query.message.edit_text(
            f"⚠️ Произошла ошибка в процессе покупки. Пожалуйста, начните заново.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return
    
    payment_id = query.data.split('_')[1]
    context.user_data['payment_method'] = payment_id
    
    # Получаем данные о товаре
    user_id = update.effective_user.id
    year = context.user_data['selected_year']
    followers_min = context.user_data.get('followers_min')
    followers_max = context.user_data.get('followers_max')
    followers = context.user_data.get('account_followers', 
                f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}")
    quantity = context.user_data['quantity']
    
    # Получаем цену
    price_per_account = context.user_data.get('account_price', 
                         get_account_price(year, followers_min, followers_max))
    total_price = price_per_account * quantity
    
    # Сохраняем в context.user_data
    context.user_data['total_price'] = total_price
    
    # Получаем текущий язык
    lang = context.user_data.get('lang', 'ru')
    
    # Предварительно проверяем доступность аккаунтов для этого пользователя
    available = get_available_accounts(year, followers_min, followers_max)
    
    # Если аккаунты недоступны, сообщаем об этом пользователю
    if available < quantity:
        await query.edit_message_text(
            LANG_TEXTS[lang]['no_accounts'],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return
    
    # Стандартные кнопки для всех методов оплаты
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='buy')],
        [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
    ]
    
    try:
        # Обработка для каждого метода оплаты
        if payment_id == 'binance':
            # Binance
            binance_id = PAYMENT_METHODS[payment_id]['link']
            
            # Тексты для разных языков
            binance_texts = {
                'ru': {
                    'title': f"💳 **Оплата через Binance**\n\n",
                    'instructions': f"ID Binance: `{binance_id}`\n\n"
                                f"1. Откройте приложение Binance\n"
                                f"2. Перейдите в раздел <Отправить по ID>\n"
                                f"3. Найдите пользователя по ID: {binance_id}\n"
                                f"4. Переведите сумму {total_price} руб, либо же в долларах по нынешнему курсу.\n"
                                f"5. После оплаты отправьте скриншот чека в этот чат\n\n"
                                f"❗️ Сохраните чек до получения товара"
                },
                'en': {
                    'title': f"💳 **Payment via Binance**\n\n",
                    'instructions': f"Binance ID: `{binance_id}`\n\n"
                                f"1. Open the Binance app\n"
                                f"2. Go to the <Send via ID> section\n"
                                f"3. Find user by ID: {binance_id}\n"
                                f"4. Transfer the amount of {total_price} RUB, or in USD at the current exchange rate\n"
                                f"5. After payment, send a screenshot of the receipt in this chat\n\n"
                                f"❗️ Keep the receipt until you receive the product"
                }
            }
            
            # Выбираем правильные тексты в зависимости от языка
            texts = binance_texts.get(lang, binance_texts['en'])
            payment_message = texts['title'] + texts['instructions']
            
        elif payment_id == 'mir':
            # Карта МИР
            card_number = "2204120112163619"
            
            mir_texts = {
                'ru': {
                    'title': f"💳 **Оплата картой МИР**\n\n",
                    'instructions': f"Номер карты: `{card_number}`\n\n"
                                  f"1. Переведите сумму {total_price} руб. на указанный номер карты\n"
                                  f"2. После оплаты отправьте скриншот чека в этот чат\n\n"
                                  f"❗️ Сохраните чек до получения товара"
                },
                'en': {
                    'title': f"💳 **Payment with MIR card**\n\n",
                    'instructions': f"Card number: `{card_number}`\n\n"
                                  f"1. Transfer the amount of {total_price} RUB to the specified card number\n"
                                  f"2. After payment, send a screenshot of the receipt in this chat\n\n"
                                  f"❗️ Keep the receipt until you receive the product"
                }
            }
            
            texts = mir_texts.get(lang, mir_texts['en'])
            payment_message = texts['title'] + texts['instructions']
            
        elif payment_id == 'yoomoney':
            # ЮMoney
            card_number = "4100116639596189"
            
            yoomoney_texts = {
                'ru': {
                    'title': f"💳 **Оплата картой ЮMoney**\n\n",
                    'instructions': f"Номер карты: `{card_number}`\n\n"
                                  f"1. Переведите сумму {total_price} руб. на указанный номер карты\n"
                                  f"2. После оплаты отправьте скриншот чека в этот чат\n\n"
                                  f"❗️ Сохраните чек до получения товара"
                },
                'en': {
                    'title': f"💳 **Payment with YooMoney card**\n\n",
                    'instructions': f"Card number: `{card_number}`\n\n"
                                  f"1. Transfer the amount of {total_price} RUB to the specified card number\n"
                                  f"2. After payment, send a screenshot of the receipt in this chat\n\n"
                                  f"❗️ Keep the receipt until you receive the product"
                }
            }
            
            texts = yoomoney_texts.get(lang, yoomoney_texts['en'])
            payment_message = texts['title'] + texts['instructions']
            
        elif payment_id == 'lolzteam':
            # LOLZTEAM
            lolzteam_url = "https://lzt.market/balance/transfer"
            
            # Создаем описание для платежа
            description = f"Instagram {year} аккаунтов: {quantity} шт. ({followers} подписчиков)"
            
            # Локализованные тексты с использованием Markdown для переноса строк
            lolzteam_texts = {
                'ru': {
                    'title': f"💳 **Оплата через LOLZTEAM**\n\n",
                    'description': f"🛒 Instagram аккаунты ({year})\n" +
                                   f"📋 Instagram аккаунты {year} года | Подписчики: {followers} | Страна: Микс\n\n",
                    'payment_info': f"💰 Сумма к оплате: {total_price} руб.\n\n" +
                                    f"1. Перейдите по ссылке LOLZTEAM\n" +
                                    f"2. Найдите пользователя `instagram_seller`\n" +
                                    f"3. Переведите сумму {total_price} руб.\n" +
                                    f"4. После перевода сделайте скриншот квитанции\n" +
                                    f"5. Отправьте скриншот в этот чат\n\n" +
                                    f"⚠️ После подтверждения платежа товар будет выдан администратором."
                },
                'en': {
                    'title': f"💳 **Payment via LOLZTEAM**\n\n",
                    'description': f"🛒 Instagram Accounts ({year})\n" +
                                   f"📋 Instagram Accounts {year} | Followers: {followers} | Country: Mixed\n\n",
                    'payment_info': f"💰 Amount to pay: {total_price} RUB\n\n" +
                                    f"1. Follow the LOLZTEAM link\n" +
                                    f"2. Find the user `instagram_seller`\n" +
                                    f"3. Transfer the amount of {total_price} RUB\n" +
                                    f"4. Take a screenshot of the receipt\n" +
                                    f"5. Send the screenshot to this chat\n\n" +
                                    f"⚠️ The product will be delivered by the administrator after payment confirmation."
                }
            }
            
            # Выбираем правильные тексты в зависимости от языка
            texts = lolzteam_texts.get(lang, lolzteam_texts['en'])
            payment_message = texts['title'] + texts['description'] + texts['payment_info']
            
            # Создаем специальную клавиатуру для LOLZTEAM с кнопкой перехода
            keyboard = [
                [InlineKeyboardButton("💰 LOLZTEAM", url=lolzteam_url)],
                [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='buy')],
                [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
            ]
        else:
            # Неизвестный метод оплаты
            logger.error(f"Неизвестный метод оплаты: {payment_id}")
            
            error_texts = {
                'ru': "❌ **Ошибка метода оплаты**\n\nВыбранный метод оплаты недоступен. Пожалуйста, выберите другой способ оплаты.",
                'en': "❌ **Payment method error**\n\nThe selected payment method is not available. Please choose another payment method."
            }
            
            payment_message = error_texts.get(lang, error_texts['en'])
            
            # Для ошибки меняем клавиатуру
            keyboard = [
                [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='buy')]
            ]
        
        # Отправляем сообщение с инструкциями оплаты
        await query.edit_message_text(
            payment_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Ошибка при обработке метода оплаты {payment_id}: {e}")
        # В случае ошибки, пробуем отправить новое сообщение
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"⚠️ Произошла ошибка при выборе способа оплаты. Пожалуйста, попробуйте снова.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton(LANG_TEXTS[lang]['back_button'], callback_data='buy')]
                ])
            )
        except Exception as e2:
            logger.error(f"Критическая ошибка при отправке сообщения об ошибке: {e2}")

async def send_review_reminder(user_id, context):
    """Отправляет напоминание оставить отзыв после покупки"""
    # Получаем язык пользователя
    conn = sqlite3.connect(USERS_DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT language FROM users WHERE id = ?', (user_id,))
    result = cursor.fetchone()
    lang = result[0] if result else 'ru'
    conn.close()
    
    # Используем локализованные тексты из словаря LANG_TEXTS
    text = LANG_TEXTS[lang]['thank_you_purchase']
    button_text = LANG_TEXTS[lang]['leave_review_button']
    
    # Клавиатура с кнопкой для отзыва
    keyboard = [
        [InlineKeyboardButton(button_text, url="https://t.me/newmee2024")],
        [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
    ]
    
    # Отправляем напоминание
    await context.bot.send_message(
        chat_id=user_id,
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def handle_review_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик для callback кнопок, связанных с отзывами"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "review_later":
        # Пользователь решил оставить отзыв позже
        lang = context.user_data.get('lang', 'ru')
        
        messages = {
            'ru': "👍 Хорошо! Вы всегда можете оставить отзыв через раздел 'Отзывы' в главном меню.",
            'en': "👍 Okay! You can always leave a review through the 'Reviews' section in the main menu."
        }
        
        await query.edit_message_text(
            messages.get(lang, messages['ru']),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )



async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик для фотографий (скриншотов оплаты)"""
    # Проверяем подписку перед выполнением действия
    if not await check_subscription(update, context):
        return
    
    user = update.effective_user
    user_id = user.id
    username = user.username
    file_id = update.message.photo[-1].file_id
    
    # Получаем язык пользователя
    user_lang = context.user_data.get('lang', 'ru')
    
    # Получаем данные о товаре для сохранения
    year = context.user_data.get('selected_year')
    followers_min = context.user_data.get('followers_min')
    followers_max = context.user_data.get('followers_max')
    followers = context.user_data.get('account_followers', 
              f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}")
    quantity = context.user_data.get('quantity', 1)
    
    # Проверяем доступность аккаунтов И блокируем их в одной атомарной операции
    try:
        accounts, account_ids = get_accounts_for_purchase(year, followers_min, followers_max, quantity, user_id)
    except Exception as e:
        logger.error(f"Ошибка при получении и блокировке аккаунтов: {e}")
        await update.message.reply_text(
            "⚠️ Произошла ошибка при обработке заказа. Пожалуйста, попробуйте еще раз или обратитесь в поддержку.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['support_link_button'], url=ADMIN_PROFILE)],
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return
    
    if not accounts or len(accounts) < quantity:
        # Уведомляем пользователя, что нет доступных аккаунтов
        await update.message.reply_text(
            "⚠️ К сожалению, выбранные вами аккаунты уже были куплены. Пожалуйста, свяжитесь с администратором для замены аккаунта или выберите другие параметры.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['support_link_button'], url=ADMIN_PROFILE)],
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        return
        
    # Сохраняем данные о покупке в bot_data для подтверждения администратором
    context.bot_data[f'purchase_{user_id}'] = {
        'year': year,
        'followers_min': followers_min,
        'followers_max': followers_max,
        'account_followers': followers,
        'quantity': quantity,
        'payment_method': context.user_data.get('payment_method'),
        'total_price': context.user_data.get('total_price'),
        'lang': user_lang,
        'screenshot_id': file_id,
        'locked_account_ids': account_ids  # Сохраняем ID заблокированных аккаунтов
    }

    # Проверяем, есть ли ключ 'payment_confirmation' в словаре LANG_TEXTS
    # Если нет, используем значения по умолчанию для каждого языка
    payment_confirmation_messages = {
        'ru': "✅ **Спасибо за оплату!**\n\n"
              "Ваш платеж отправлен на проверку администратору. "
              "Мы уведомим вас, как только платеж будет подтвержден.",
        'en': "✅ **Thank you for your payment!**\n\n"
              "Your payment has been sent to the administrator for verification. "
              "We will notify you as soon as the payment is confirmed."
    }
    
    # Используем локализованное сообщение в зависимости от языка пользователя
    confirmation_message = payment_confirmation_messages.get(user_lang, payment_confirmation_messages['ru'])
    
    # Уведомляем пользователя на его языке и добавляем кнопку возврата в главное меню
    await update.message.reply_text(
        confirmation_message,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(LANG_TEXTS[user_lang]['menu_button'], callback_data='back_to_menu')]
        ]),
        parse_mode='Markdown'
    )

    # Данные для подписи администратору (всегда на русском)
    payment_method = context.user_data.get('payment_method', 'card')
    payment = PAYMENT_METHODS.get(payment_method, {}).get('name', 'Н/Д')
    price = context.user_data.get('total_price', 'Н/Д')
    
    # Уведомляем администратора (СТРОГО на русском)
    admin_caption = (
        f"🔄 **Новый платеж на проверку**\n\n"
        f"Пользователь: @{username or 'Нет имени'} (ID: {user_id})\n"
        f"Товар: Instagram {year} года\n"
        f"Подписчики: {followers}\n"
        f"Покупка: {quantity} аккаунт(ов)\n"
        f"Способ оплаты: {payment}\n"
        f"Сумма: {price} руб."
    )

    # Отправляем сообщение каждому администратору
    for admin_id in ADMIN_CHAT_ID:
        try:
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=file_id,
                caption=admin_caption,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Подтвердить", callback_data=f'admin_confirm_{user_id}')],
                    [InlineKeyboardButton("❌ Отклонить", callback_data=f'admin_reject_{user_id}')]
                ]),
                parse_mode='Markdown'
            )
            logger.info(f"Уведомление о платеже отправлено администратору {admin_id}")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления администратору {admin_id}: {e}")
            # Попробуем отправить текстовое сообщение, если с фото не получилось
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=f"{admin_caption}\n\n⚠️ Не удалось отправить фото платежа.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("✅ Подтвердить", callback_data=f'admin_confirm_{user_id}')],
                        [InlineKeyboardButton("❌ Отклонить", callback_data=f'admin_reject_{user_id}')]
                    ]),
                    parse_mode='Markdown'
                )
                logger.info(f"Отправлено текстовое уведомление администратору {admin_id} (без фото)")
            except Exception as e2:
                logger.error(f"Полный сбой при отправке уведомления администратору {admin_id}: {e2}")

async def notify_empty_database(context):
    """
    Отправляет всем администраторам уведомление о том, что база данных аккаунтов пуста.
    
    :param context: Контекст бота
    """
    alert_message = (
        "🚨 **ВНИМАНИЕ! База данных аккаунтов ПУСТА!**\n\n"
        "В базе данных не осталось ни одного аккаунта.\n"
        "Требуется срочное пополнение базы аккаунтов!"
    )
    
    for admin_id in ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=alert_message,
                parse_mode='Markdown'
            )
            logger.info(f"Отправлено уведомление о пустой базе данных администратору {admin_id}")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления админу {admin_id} о пустой базе данных: {e}")


# Модифицированная функция handle_admin_confirmation
async def handle_admin_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик подтверждения/отклонения платежа администратором"""
    query = update.callback_query
    await query.answer()

    # Получаем данные из callback_data
    parts = query.data.split('_')
    action = parts[1]  # confirm или reject
    user_id = int(parts[2])  # ID пользователя

    # Удаляем кнопки из старого сообщения
    await query.edit_message_reply_markup(reply_markup=None)
    
    # Получаем данные покупки из bot_data
    purchase_key = f'purchase_{user_id}'
    if purchase_key not in context.bot_data:
        await query.edit_message_caption(
            caption=f"⚠️ Ошибка: данные о покупке не найдены для пользователя {user_id}",
            parse_mode='Markdown'
        )
        return
    
    purchase_data = context.bot_data[purchase_key]
    user_lang = purchase_data.get('lang', 'ru')
    
    if action == 'confirm':
        # Этот код остается почти без изменений, 
        # но мы используем уже заблокированные аккаунты, а не ищем новые
        
        try:
            # Получаем информацию о покупке
            year = purchase_data.get('year')
            followers_min = purchase_data.get('followers_min')
            followers_max = purchase_data.get('followers_max')
            followers = purchase_data.get('account_followers', 
                       f"{followers_min}+" if followers_min == followers_max else f"{followers_min}-{followers_max}")
            quantity = purchase_data.get('quantity', 1)
            total_price = purchase_data.get('total_price', 0)
            
            # Получаем ID заблокированных аккаунтов, которые были ранее сохранены
            locked_account_ids = purchase_data.get('locked_account_ids', [])
            
            # Если у нас нет заблокированных аккаунтов, значит что-то пошло не так
            if not locked_account_ids:
                await query.edit_message_caption(
                    caption=f"⚠️ Ошибка: заблокированные аккаунты не найдены для пользователя {user_id}",
                    parse_mode='Markdown'
                )
                return
            
            # Получаем информацию о самих аккаунтах из базы данных
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            
            # Формируем запрос с нужным количеством плейсхолдеров
            placeholders = ','.join(['?' for _ in locked_account_ids])
            cursor.execute(f'''
                SELECT * FROM accounts WHERE id IN ({placeholders})
            ''', locked_account_ids if isinstance(locked_account_ids, list) else [locked_account_ids])
            
            accounts = cursor.fetchall()
            conn.close()
            
            if not accounts or len(accounts) < quantity:
                # Если аккаунтов не хватает, сообщаем об ошибке
                await query.edit_message_caption(
                    caption=f"⚠️ Ошибка: не удалось найти все заблокированные аккаунты",
                    parse_mode='Markdown'
                )
                return
            
            # Локализованные метки для файла с аккаунтами
            labels = {
                'ru': {
                    'login': 'Логин',
                    'password': 'Пароль',
                    'email': 'Email',
                    'email_password': 'Пароль email'
                },
                'en': {
                    'login': 'Login',
                    'password': 'Password',
                    'email': 'Email',
                    'email_password': 'Email password'
                }
            }
            
            # Выбираем правильные метки в зависимости от языка пользователя
            l = labels.get(user_lang, labels['ru'])
            
            # Формируем список аккаунтов
            account_ids = []
            accounts_text = ""
            
            # Добавляем информацию о типе аккаунтов в начало файла
            title = ACCOUNT_DESCRIPTIONS[user_lang]['title'].format(year=year)
            short_description = ACCOUNT_DESCRIPTIONS[user_lang]['short_description'].format(year=year, followers=followers)
            
            accounts_text += f"{title}\n"
            accounts_text += f"{short_description}\n\n"
            
            for i, account in enumerate(accounts[:quantity], 1):
                account_id = account[0]
                login = account[1]
                password = account[2]
                email = account[3]
                email_password = account[4]
                
                account_ids.append(account_id)
                accounts_text += f"{i}. {l['login']}: {login} | {l['password']}: {password} | {l['email']}: {email} | {l['email_password']}: {email_password}\n\n"
                
                # Добавляем аккаунт в список проданных
                add_to_sold_accounts(account_id, user_id, total_price // quantity)
            
            # Создаем текстовый файл с аккаунтами
            from io import BytesIO
            accounts_file = BytesIO(accounts_text.encode('utf-8'))
            accounts_file.name = f"accounts_{user_id}.txt"
            
            # Удаляем аккаунты из базы данных
            delete_accounts(account_ids)
            
            # Описание аккаунтов для админа
            account_description = f"Instagram {year}, {followers} подписчиков"
            
            # Уведомляем администратора
            await query.edit_message_caption(
                caption=f"✅ Платеж подтвержден! Пользователю отправлено {quantity} аккаунтов.\nТип: {account_description}",
                parse_mode='Markdown'
            )
            
            # Отправляем аккаунты пользователю БЕЗ кнопки "В главное меню"
            await context.bot.send_document(
                chat_id=user_id,
                document=accounts_file,
                caption=LANG_TEXTS[user_lang]['mass_purchase'].format(count=quantity)
                # Убрана клавиатура с кнопкой "В главное меню"
            )
            
            # Проверяем сколько похожих аккаунтов осталось
            remaining_similar = get_available_accounts(year, followers_min, followers_max)
            
            # Проверяем сколько всего аккаунтов осталось
            total_remaining = get_total_accounts_count()
            
            # Отправляем уведомление администратору о количестве оставшихся аккаунтов
            admin_stats = (
                f"📊 **Статистика аккаунтов после продажи**\n\n"
                f"Осталось аккаунтов {year} года с {followers} подписчиков: **{remaining_similar}**\n"
                f"Всего аккаунтов в базе: **{total_remaining}**"
            )
            
            # Отправляем это сообщение всем администраторам
            for admin_id in ADMIN_CHAT_ID:
                try:
                    await context.bot.send_message(
                        chat_id=admin_id,
                        text=admin_stats,
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.error(f"Ошибка при отправке статистики админу {admin_id}: {e}")
            
            # Проверяем, не закончились ли все аккаунты в базе
            if total_remaining == 0:
                # Если база пуста, отправляем специальное уведомление
                await notify_empty_database(context)
            
            # После успешной отправки аккаунтов, отправляем напоминание об отзыве
            await send_review_reminder(user_id, context)
            
            # Удаляем данные о покупке из bot_data
            if purchase_key in context.bot_data:
                del context.bot_data[purchase_key]
            
        except Exception as e:
            logger.error(f"Ошибка при подтверждении оплаты: {e}")
            await query.edit_message_caption(
                caption=f"⚠️ Произошла ошибка при обработке платежа: {str(e)}",
                parse_mode='Markdown'
            )
    
    elif action == 'reject':
        # Отклоняем платеж
        await query.edit_message_caption(
            caption="❌ Платеж отклонен администратором.",
            parse_mode='Markdown'
        )
        
        # Уведомляем пользователя
        await context.bot.send_message(
            chat_id=user_id,
            text="❌ Ваш платеж был отклонен. Пожалуйста, свяжитесь с поддержкой для уточнения деталей.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['support_link_button'], url=ADMIN_PROFILE)],
                [InlineKeyboardButton(LANG_TEXTS[user_lang]['menu_button'], callback_data='back_to_menu')]
            ])
        )
        
        # Разблокируем аккаунты, если они были заблокированы
        if 'locked_account_ids' in purchase_data:
            unlock_accounts(purchase_data['locked_account_ids'])
        
        # Удаляем данные о покупке из bot_data
        if purchase_key in context.bot_data:
            del context.bot_data[purchase_key]

def get_total_accounts_count():
    """
    Возвращает общее количество аккаунтов в базе данных.
    
    :return: Количество аккаунтов
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Выполняем запрос к базе данных для подсчета всех доступных аккаунтов
    cursor.execute('SELECT COUNT(*) FROM accounts WHERE id NOT IN (SELECT account_id FROM sold_accounts)')
    
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else 0

async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик загрузки файла"""
    user = update.effective_user
    
    # Правильная проверка на администратора
    if not is_admin(user.id):  # Используем функцию is_admin
        return
    
    # Здесь должна быть логика обработки файла
    # Например, если это файл с аккаунтами для импорта
    file = await update.message.document.get_file()
    file_path = f"temp_{user.id}.txt"
    await file.download_to_drive(file_path)
    
    # Добавляем аккаунты из файла
    result = add_accounts_from_file(file_path)
    
    if result:
        await update.message.reply_text(f"✅ Добавлено {result} аккаунтов из файла.")
    else:
        await update.message.reply_text("❌ Ошибка при обработке файла.")
    
    # Удаляем временный файл
    if os.path.exists(file_path):
        os.remove(file_path)

async def update_accounts_db(update, context):
    # Ваша реализация функции здесь
    await update.message.reply_text("Обновление базы данных аккаунтов...")
    # Добавьте вашу логику обновления базы данных

async def broadcast_message(update, context):
    """Функция для рассылки сообщений всем пользователям"""
    user = update.effective_user
    
    # Проверяем, является ли пользователь администратором
    if not is_admin(user.id):
        logger.warning(f"Пользователь {user.id} пытался использовать команду рассылки")
        return
    
    logger.info(f"Администратор {user.id} запустил команду рассылки")
    context.user_data['waiting_for_broadcast'] = True
    await update.message.reply_text(
        LANG_TEXTS[context.user_data.get('lang', 'ru')]['broadcast_prompt']
    )

async def add_account_manually(update, context):
    """Функция для ручного добавления аккаунта"""
    user = update.effective_user
    
    # Правильная проверка на администратора
    if not is_admin(user.id):  # Используем функцию is_admin
        return
    
    context.user_data['waiting_for_account'] = True
    await update.message.reply_text(
        LANG_TEXTS[context.user_data.get('lang', 'ru')]['add_account_format']
    )

async def get_bot_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /stats, который показывает статистику бота админам"""
    user = update.effective_user
    
    # Проверяем, является ли пользователь администратором
    if str(user.id) not in ADMIN_CHAT_ID:
        return
    
    # Получаем статистику, используя существующую функцию
    stats = get_bot_stats()
    
    # Форматируем сообщение с учетом языка пользователя
    lang = context.user_data.get('lang', 'ru')
    message = LANG_TEXTS[lang]['stats'].format(
        total_users=stats['total_users'],
        active_users=stats['active_users'],
        total_accounts=stats['total_accounts'],
        sold_accounts=stats['sold_accounts'],
        revenue=stats['revenue']
    )
    
    # Отправляем статистику администратору
    await update.message.reply_text(message, parse_mode='Markdown')

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Исключение для административных команд
    if str(update.effective_user.id) in ADMIN_CHAT_ID:
        # Для админов не проверяем подписку, чтобы они всегда имели доступ
        pass
    else:
        # Для обычных пользователей проверяем подписку
        if not await check_subscription(update, context):
            return
    
    text = update.message.text
    user = update.effective_user
    
    # Если ожидается ввод количества, передаем управление в handle_quantity_input
    if context.user_data.get('waiting_for_quantity'):
        await handle_quantity_input(update, context)
        return
    
    # Handle broadcast message
    if str(user.id) in ADMIN_CHAT_ID and context.user_data.get('waiting_for_broadcast'):
        logger.info(f"Получено сообщение для рассылки от администратора: {text[:20]}...")
        context.user_data['waiting_for_broadcast'] = False
        
        # Сначала подтверждаем получение сообщения
        confirm_msg = await update.message.reply_text("✅ Сообщение получено. Начинаю рассылку...")
        
        # Код обработки рассылки...
        
    # Handle manual account addition
    if str(user.id) in ADMIN_CHAT_ID and context.user_data.get('waiting_for_account'):
        context.user_data['waiting_for_account'] = False
        
        parts = text.split(':')
        if len(parts) < 7:
            await update.message.reply_text("❌ Invalid format. Please use: login:password:email:email_password:year:price:followers")
            return
        
        login, password, email, email_password, year, price, followers = parts[:7]
        
        if add_account(login, password, email, email_password, year, price, followers):
            await update.message.reply_text(LANG_TEXTS[context.user_data.get('lang', 'ru')]['account_added'])
        else:
            await update.message.reply_text("❌ Error adding account. Please check the format.")

async def setup_bot_commands(application):
    """
    Настройка встроенных команд бота для обычных пользователей и администраторов.
    Добавлена обработка таймаутов.
    """
    try:
        # Создаем список обычных команд для всех пользователей
        user_commands = [
            telegram.BotCommand("start", "Начать работу с ботом"),
            telegram.BotCommand("help", "Получить помощь"),
            telegram.BotCommand("menu", "Вернуться в главное меню")
        ]
        
        # Создаем расширенный список команд для администраторов
        admin_commands = user_commands + [
            telegram.BotCommand("update", "Обновить базу данных аккаунтов"),
            telegram.BotCommand("stats", "Просмотр статистики бота"),
            telegram.BotCommand("broadcast", "Рассылка сообщений всем пользователям"),
            telegram.BotCommand("addaccount", "Добавить аккаунт вручную")
        ]
        
        # Устанавливаем обычные команды для всех пользователей с увеличенным таймаутом
        try:
            await application.bot.set_my_commands(user_commands, read_timeout=30, write_timeout=30)
        except telegram.error.TimedOut as e:
            logger.warning(f"Таймаут при установке команд для всех пользователей: {e}")
        except Exception as e:
            logger.error(f"Ошибка при установке команд для всех пользователей: {e}")
        
        # Устанавливаем расширенные команды для каждого администратора
        for admin_id in ADMIN_CHAT_ID:
            try:
                await application.bot.set_my_commands(
                    admin_commands,
                    scope=telegram.BotCommandScopeChat(chat_id=admin_id),
                    read_timeout=30,
                    write_timeout=30
                )
            except telegram.error.TimedOut as e:
                logger.warning(f"Таймаут при установке команд для администратора {admin_id}: {e}")
            except Exception as e:
                logger.error(f"Ошибка при установке команд для администратора {admin_id}: {e}")
        
        logger.info("Bot commands have been set up")
    except Exception as e:
        logger.error(f"Критическая ошибка при настройке команд бота: {e}")
        # Продолжаем работу, даже если не удалось установить команды

# Добавьте новый обработчик команды help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    user = update.effective_user
    lang = context.user_data.get('lang', 'ru')
    
    # Проверяем, является ли пользователь администратором
    if str(user.id) in ADMIN_CHAT_ID:
        help_text = LANG_TEXTS[lang]['admin_help']
    else:
        # Для обычных пользователей показываем краткую справку по командам
        help_text = (
            "**Доступные команды:**\n"
            "/start - Начать работу с ботом\n"
            "/help - Получить помощь\n"
            "/menu - Вернуться в главное меню"
        )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

def lock_accounts(account_ids, user_id):
    """
    Блокирует аккаунты для конкретного пользователя
    
    :param account_ids: Список ID аккаунтов для блокировки
    :param user_id: ID пользователя, который блокирует аккаунты
    :return: True если блокировка успешна, False если нет
    """
    if not account_ids:
        return False
    
    # Сначала очищаем устаревшие блокировки
    cleanup_expired_locks()
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Создаем таблицу locked_accounts, если она не существует
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS locked_accounts (
                account_id INTEGER PRIMARY KEY,
                user_id INTEGER,
                locked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Проверяем, не заблокированы ли уже некоторые аккаунты другими пользователями
        placeholders = ','.join(['?' for _ in account_ids])
        cursor.execute(f'''
            SELECT account_id, user_id FROM locked_accounts
            WHERE account_id IN ({placeholders}) AND user_id != ?
        ''', account_ids + [user_id])
        
        locked_by_others = cursor.fetchall()
        if locked_by_others:
            # Если некоторые аккаунты уже заблокированы другими пользователями, возвращаем False
            logger.warning(f"Аккаунты {[row[0] for row in locked_by_others]} уже заблокированы другими пользователями")
            return False
        
        # Блокируем аккаунты для пользователя, используя транзакцию
        for account_id in account_ids:
            # Сначала удаляем существующие блокировки этого пользователя (если есть)
            cursor.execute('''
                DELETE FROM locked_accounts
                WHERE account_id = ? AND user_id = ?
            ''', (account_id, user_id))
            
            # Затем создаем новую блокировку
            cursor.execute('''
                INSERT OR REPLACE INTO locked_accounts (account_id, user_id, locked_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (account_id, user_id))
        
        conn.commit()
        logger.info(f"Аккаунты {account_ids} успешно заблокированы для пользователя {user_id}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при блокировке аккаунтов: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def unlock_accounts(account_ids, user_id=None):
    """
    Разблокирует аккаунты
    
    :param account_ids: Список ID аккаунтов для разблокировки
    :param user_id: ID пользователя (если указан, разблокирует только его блокировки)
    :return: True если разблокировка успешна, False если нет
    """
    if not account_ids:
        return True
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Используем exclusive режим транзакции
        conn.isolation_level = 'EXCLUSIVE'
        
        if user_id is not None:
            # Если указан user_id, разблокируем только аккаунты, заблокированные этим пользователем
            placeholders = ','.join(['?' for _ in account_ids])
            cursor.execute(f'''
                DELETE FROM locked_accounts 
                WHERE account_id IN ({placeholders}) AND user_id = ?
            ''', account_ids + [user_id])
        else:
            # Иначе разблокируем все указанные аккаунты
            placeholders = ','.join(['?' for _ in account_ids])
            cursor.execute(f'''
                DELETE FROM locked_accounts 
                WHERE account_id IN ({placeholders})
            ''', account_ids)
        
        conn.commit()
        logger.info(f"Аккаунты {account_ids} успешно разблокированы" + (f" для пользователя {user_id}" if user_id else ""))
        return True
    except Exception as e:
        logger.error(f"Ошибка при разблокировке аккаунтов: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Проверяет, подписан ли пользователь на канал.
    Возвращает True, если подписан или если пользователь является администратором.
    В случае отсутствия подписки, отправляет сообщение с просьбой подписаться.
    """
    user_id = update.effective_user.id
    
    # Администраторы всегда "подписаны"
    if str(user_id) in ADMIN_CHAT_ID:
        return True
    
    # Язык интерфейса
    lang = context.user_data.get('lang', 'ru')
    
    try:
        # Получаем информацию о статусе пользователя в канале
        chat_member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        status = chat_member.status
        
        # Проверяем, подписан ли пользователь
        if status in ["member", "administrator", "creator"]:
            # Обновляем статус подписки в базе данных
            update_subscription_status(user_id, True)
            return True
        else:
            # Пользователь не подписан, отправляем напоминание
            channel_link = f"https://t.me/{CHANNEL_ID.lstrip('@')}"
            keyboard = [
                [InlineKeyboardButton(LANG_TEXTS[lang]['subscribe_button'], url=channel_link)],
                [InlineKeyboardButton(LANG_TEXTS[lang]['subscribed_button'], callback_data='check_subscription')]
            ]
            
            # Определяем, какой тип обновления пришел и отправляем соответствующее сообщение
            if update.callback_query:
                await update.callback_query.message.edit_text(
                    LANG_TEXTS[lang]['check_subscription'],
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
            elif update.message:
                await update.message.reply_text(
                    LANG_TEXTS[lang]['check_subscription'],
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                
            # Обновляем статус подписки в базе данных
            update_subscription_status(user_id, False)
            return False
    except Exception as e:
        logger.error(f"Ошибка при проверке подписки: {e}")
        # В случае ошибки, считаем, что пользователь подписан
        return True

# Добавьте новый обработчик команды menu
async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /menu для быстрого возврата в главное меню"""
    user = update.effective_user
    
    # Проверяем подписку пользователя на канал
    try:
        chat_member = await context.bot.get_chat_member(CHANNEL_ID, user.id)
        is_subscribed = chat_member.status in ["member", "administrator", "creator"]
        update_subscription_status(user.id, is_subscribed)
        
        if not is_subscribed:
            # Если не подписан, отправляем сообщение с просьбой подписаться
            channel_link = f"https://t.me/{CHANNEL_ID.lstrip('@')}"
            lang = context.user_data.get('lang', 'ru')
            keyboard = [
                [InlineKeyboardButton(LANG_TEXTS[lang]['subscribe_button'], url=channel_link)],
                [InlineKeyboardButton(LANG_TEXTS[lang]['subscribed_button'], callback_data='check_subscription')]
            ]
            await update.message.reply_text(
                LANG_TEXTS[lang]['check_subscription'],
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
    except Exception as e:
        logger.error(f"Ошибка при проверке подписки: {e}")
    
    # Отправляем сообщение с клавиатурой главного меню
    lang = context.user_data.get('lang', 'ru')
    keyboard = [
        [InlineKeyboardButton(LANG_TEXTS[lang]['buy_button'], callback_data='buy')],
        [InlineKeyboardButton(LANG_TEXTS[lang]['profile_button'], callback_data='profile')],
        [InlineKeyboardButton(LANG_TEXTS[lang]['reviews_button'], callback_data='reviews')],
        [InlineKeyboardButton(LANG_TEXTS[lang]['faq_button'], callback_data='faq')],
        [InlineKeyboardButton(LANG_TEXTS[lang]['support_button'], callback_data='support')]
    ]
    
    await update.message.reply_text(
        LANG_TEXTS[lang]['menu_welcome'],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# Определяем функцию setup_handlers
def setup_handlers(application):
    """
    Настройка всех обработчиков для бота.
    """
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("menu", menu_command))
    
    # Команды администратора - теперь проверка на администратора внутри функций
    application.add_handler(CommandHandler("update", update_accounts_db))
    application.add_handler(CommandHandler("stats", get_bot_stats_command))
    application.add_handler(CommandHandler("broadcast", broadcast_message))
    application.add_handler(CommandHandler("addaccount", add_account_manually))
    
    # Callback query handlers
    application.add_handler(CallbackQueryHandler(choose_language, pattern=r'^lang_'))
    application.add_handler(CallbackQueryHandler(check_user_subscription, pattern='check_subscription'))
    application.add_handler(CallbackQueryHandler(handle_buy, pattern=r'^buy$'))
    application.add_handler(CallbackQueryHandler(handle_year, pattern=r'^year_'))
    application.add_handler(CallbackQueryHandler(handle_followers, pattern=r'^followers_'))
    application.add_handler(CallbackQueryHandler(handle_payment_method, pattern=r'^payment_'))
    application.add_handler(CallbackQueryHandler(handle_profile, pattern=r'^profile$'))
    application.add_handler(CallbackQueryHandler(handle_faq, pattern=r'^faq$'))
    application.add_handler(CallbackQueryHandler(handle_support, pattern=r'^support$'))
    application.add_handler(CallbackQueryHandler(handle_back_to_menu, pattern=r'^back_to_menu$'))
    application.add_handler(CallbackQueryHandler(handle_admin_confirmation, pattern=r'^admin_'))
    
    # Новые обработчики
    application.add_handler(CallbackQueryHandler(handle_reviews, pattern=r'^reviews$'))
    application.add_handler(CallbackQueryHandler(handle_review_callback, pattern=r'^review_'))

    # Message handlers
    application.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_file))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))


async def main():
    try:
        # Создаем экземпляр Application
        application = Application.builder().token(TOKEN).build()

        # Настраиваем обработчики
        setup_handlers(application)

        # Инициализируем базу данных
        init_db()
        
        # Очищаем все существующие блокировки при запуске бота
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            try:
                cursor.execute('DELETE FROM locked_accounts')
                conn.commit()
                logger.info("Очищены все блокировки аккаунтов при запуске бота")
            except Exception as e:
                logger.error(f"Ошибка при очистке блокировок при запуске: {e}")
            finally:
                conn.close()
        except Exception as e:
            logger.error(f"Критическая ошибка при очистке блокировок: {e}")
        
        # Запускаем периодическую очистку блокировок
        try:
            await start_periodic_cleanup(application)
            logger.info("Запущена периодическая очистка блокировок")
        except Exception as e:
            logger.error(f"Ошибка при запуске периодической очистки: {e}")
        
        # Устанавливаем команды бота (с обработкой возможных ошибок)
        try:
            await setup_bot_commands(application)
        except Exception as e:
            logger.error(f"Ошибка при установке команд бота: {e}")
            # Продолжаем работу, даже если не удалось установить команды

        # Запускаем бота
        logger.info("Бот запускается...")
        await application.run_polling(allowed_updates=telegram.Update.ALL_TYPES, 
                                     read_timeout=30, write_timeout=30, 
                                     connect_timeout=20, pool_timeout=30)
        await application.idle()
    except Exception as e:
        logger.critical(f"Критическая ошибка при запуске бота: {e}")
        raise
    
    # Запуск бота
if __name__ == '__main__':
    print("Запуск бота...")
    try:
        # Применяем nest_asyncio для работы с уже запущенным циклом событий
        nest_asyncio.apply()
        
        # Запускаем основную функцию
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен пользователем")
    except Exception as e:
        print(f"Критическая ошибка при запуске бота: {e}")
        logger.critical(f"Критическая ошибка при запуске бота: {e}")