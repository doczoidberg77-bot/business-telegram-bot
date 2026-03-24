"""
Модуль бизнес-логики для работы с базой данных продаж.

Все функции работают только с данными:
- Принимают параметры
- Работают с БД
- Возвращают результаты
- НЕ используют input() или print()
"""

import sqlite3
from datetime import datetime
import pandas as pd

# Константа для процента прибыли
PROFIT_PERCENTAGE = 0.30

def init_database():
    """Создаёт базу данных и таблицу, если их нет"""
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            price REAL,
            quantity INTEGER,
            revenue REAL,
            profit REAL
        )
    """)
    conn.commit()
    conn.close()

def add_sale(price, quantity):
    """
    Добавляет новую продажу в базу данных.
    
    Args:
        price (float): Цена товара
        quantity (int): Количество товара
    
    Returns:
        dict: Словарь с результатом операции:
            {
                'success': True/False,
                'id': int,  # ID созданной записи
                'date': str,  # Дата и время
                'revenue': float,  # Выручка
                'profit': float  # Прибыль
            }
    """
    revenue = price * quantity
    profit = revenue * PROFIT_PERCENTAGE
    date_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO sales (date, price, quantity, revenue, profit)
        VALUES (?, ?, ?, ?, ?)
    """, (date_str, price, quantity, revenue, profit))
    
    # Получаем ID созданной записи
    sale_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    return {
        'success': True,
        'id': sale_id,
        'date': date_str,
        'price': price,
        'quantity': quantity,
        'revenue': revenue,
        'profit': profit
    }

def get_all_sales():
    """
    Получает все продажи из базы данных.
    
    Returns:
        list: Список кортежей (id, date, price, quantity, revenue, profit)
              Если база пуста, возвращает пустой список
    """
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM sales ORDER BY id")
    rows = cursor.fetchall()
    
    conn.close()
    return rows

def get_last_sales(n):
    """
    Получает последние n продаж из базы данных.
    
    Args:
        n (int): Количество последних продаж
    
    Returns:
        list: Список кортежей (id, date, price, quantity, revenue, profit)
              Если база пуста, возвращает пустой список
    """
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM sales ORDER BY id DESC LIMIT ?", (n,))
    rows = cursor.fetchall()
    
    conn.close()
    return rows

def get_totals():
    """
    Получает общую статистику продаж.
    
    Returns:
        dict: Словарь со статистикой:
            {
                'total_count': int,  # Всего продаж
                'total_revenue': float,  # Общая выручка (0 если нет продаж)
                'total_profit': float  # Общая прибыль (0 если нет продаж)
            }
    """
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT SUM(revenue) FROM sales")
    total_revenue = cursor.fetchone()[0] or 0.0
    
    cursor.execute("SELECT SUM(profit) FROM sales")
    total_profit = cursor.fetchone()[0] or 0.0
    
    cursor.execute("SELECT COUNT(*) FROM sales")
    total_count = cursor.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'total_count': total_count,
        'total_revenue': total_revenue,
        'total_profit': total_profit
    }

def export_to_excel(filename="sales_report.xlsx"):
    """
    Выгружает данные из SQLite в Excel файл.
    
    Args:
        filename (str): Имя файла для сохранения (по умолчанию "sales_report.xlsx")
    
    Returns:
        dict: Словарь с результатом операции:
            {
                'success': True/False,
                'filename': str,  # Имя файла
                'count': int,  # Количество записей (0 если база пуста)
                'message': str  # Сообщение об ошибке или успехе
            }
    """
    try:
        conn = sqlite3.connect("sales.db")
        
        # Читаем все данные из таблицы sales с помощью pandas
        df = pd.read_sql_query("SELECT * FROM sales ORDER BY id", conn)
        
        conn.close()
        
        if df.empty:
            return {
                'success': False,
                'filename': filename,
                'count': 0,
                'message': 'База данных пуста. Нет данных для выгрузки.'
            }
        
        # Переименовываем колонки
        df = df.rename(columns={
            'id': 'номер п/п',
            'date': 'дата',
            'price': 'цена',
            'quantity': 'кол-во',
            'revenue': 'выручка',
            'profit': 'прибыль'
        })
        
        # Сохраняем в Excel файл
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return {
            'success': True,
            'filename': filename,
            'count': len(df),
            'message': f'Данные успешно выгружены в файл {filename}'
        }
    except Exception as e:
        return {
            'success': False,
            'filename': filename,
            'count': 0,
            'message': f'Ошибка при выгрузке: {str(e)}'
        }

def delete_sale(sale_id):
    """
    Удаляет продажу из базы данных по ID.
    
    Args:
        sale_id (int): ID записи для удаления
    
    Returns:
        dict: Словарь с результатом операции:
            {
                'success': True/False,
                'id': int,  # ID удалённой записи (если успешно)
                'message': str  # Сообщение об ошибке или успехе
            }
    """
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()
    
    # Сначала проверяем, существует ли запись
    cursor.execute("SELECT * FROM sales WHERE id = ?", (sale_id,))
    existing_record = cursor.fetchone()
    
    if existing_record is None:
        conn.close()
        return {
            'success': False,
            'id': sale_id,
            'message': f'Запись с ID {sale_id} не найдена в базе данных.'
        }
    
    # Сохраняем данные удаляемой записи для сообщения
    deleted_data = {
        'id': existing_record[0],
        'date': existing_record[1],
        'price': existing_record[2],
        'quantity': existing_record[3],
        'revenue': existing_record[4],
        'profit': existing_record[5]
    }
    
    # Удаляем запись
    cursor.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
    
    conn.commit()
    conn.close()
    
    return {
        'success': True,
        'id': sale_id,
        'deleted_data': deleted_data,
        'message': f'Запись с ID {sale_id} успешно удалена.'
    }


