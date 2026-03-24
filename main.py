"""
Главный файл программы учёта продаж.

Содержит только UI-логику (меню, ввод/вывод).
Вся бизнес-логика работы с БД вынесена в модуль sales_db.py
"""

from sales_db import (
    init_database,
    add_sale as db_add_sale,
    get_all_sales,
    get_last_sales,
    get_totals,
    export_to_excel
)

def show_add_sale():
    """UI-функция для добавления продажи"""
    try:
        price_input = input("Введите цену товара (в рублях): ")
        quantity_input = input("Введите количество товара (штук): ")

        price = float(price_input)
        quantity = int(quantity_input)

        # Вызываем бизнес-логику
        result = db_add_sale(price, quantity)

        # Выводим результат
        print("------ Результат ------")
        print("Цена товара:", result['price'], "руб.")
        print("Количество:", result['quantity'], "шт.")
        print("Выручка:", result['revenue'], "руб.")
        print("Прибыль (30%):", result['profit'], "руб.")
        print("Данные сохранены в базу sales.db")
    except ValueError:
        print("Ошибка: введите корректные числа")
    except Exception as e:
        print(f"Ошибка при добавлении продажи: {e}")

def show_all_sales():
    """UI-функция для отображения всех продаж"""
    rows = get_all_sales()
    
    if not rows:
        print("База данных пуста. Нет записей.")
    else:
        print("\n------ Все записи ------")
        print(f"{'ID':<5} {'Дата':<20} {'Цена':<10} {'Кол-во':<8} {'Выручка':<12} {'Прибыль':<12}")
        print("-" * 75)
        for row in rows:
            print(f"{row[0]:<5} {row[1]:<20} {row[2]:<10.2f} {row[3]:<8} {row[4]:<12.2f} {row[5]:<12.2f}")

def show_last_5_sales():
    """UI-функция для отображения последних 5 продаж"""
    rows = get_last_sales(5)
    
    if not rows:
        print("База данных пуста. Нет записей.")
    else:
        print("\n------ Последние 5 продаж ------")
        print(f"{'ID':<5} {'Дата':<20} {'Цена':<10} {'Кол-во':<8} {'Выручка':<12} {'Прибыль':<12}")
        print("-" * 75)
        for row in rows:
            print(f"{row[0]:<5} {row[1]:<20} {row[2]:<10.2f} {row[3]:<8} {row[4]:<12.2f} {row[5]:<12.2f}")

def show_total_revenue():
    """UI-функция для отображения общей статистики"""
    totals = get_totals()
    
    if totals['total_count'] == 0:
        print("База данных пуста. Общая выручка: 0 руб.")
    else:
        print("\n------ Общая статистика ------")
        print(f"Всего продаж: {totals['total_count']}")
        print(f"Общая выручка: {totals['total_revenue']:.2f} руб.")
        print(f"Общая прибыль: {totals['total_profit']:.2f} руб.")

def show_export_to_excel():
    """UI-функция для экспорта в Excel"""
    result = export_to_excel()
    
    if result['success']:
        print(f"\n{result['message']}")
        print(f"Всего записей: {result['count']}")
    else:
        print(f"\n{result['message']}")

# Инициализация базы данных
init_database()

# Главное меню
while True:
    print("\n=== Система учёта продаж ===")
    print("1. Добавить новую продажу")
    print("2. Показать все записи")
    print("3. Показать последние 5 продаж")
    print("4. Показать общую выручку")
    print("5. Выгрузить данные в Excel")
    print("6. Выход")
    
    choice = input("\nВыберите действие (1-6): ")
    
    if choice == "1":
        show_add_sale()
    elif choice == "2":
        show_all_sales()
    elif choice == "3":
        show_last_5_sales()
    elif choice == "4":
        show_total_revenue()
    elif choice == "5":
        show_export_to_excel()
    elif choice == "6":
        print("До свидания!")
        break
    else:
        print("Неверный выбор. Попробуйте снова.")
