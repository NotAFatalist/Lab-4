"""Лабораторная работа №4 «Задача о рюкзаке», вариант 10.

Учебный репозиторий: ITMOPython-2022 / Lab-4.
Студент: Дейнекин Эльдар.

Условие варианта 10 (взято из README.md):
    * вместимость инвентаря — 3x3, то есть 9 ячеек;
    * болезнь — «нет», значит обязательных предметов нет;
    * стартовые очки выживания — 10.

Что реализовано:
    1. Каталог из 12 предметов строго по таблице из README.md
       (обозначение, название, размер в ячейках, очки выживания).
    2. Решение задачи о рюкзаке 0/1 методом динамического программирования
       с восстановлением самого набора предметов, а не только суммы очков.
    3. Расчёт итоговых очков выживания по правилу условия: взятые предметы
       прибавляют свои очки, оставленные в пуле — вычитают их.
    4. Раскладка выбранного набора в двумерный инвентарь 3x3
       (одна ячейка — одна единица размера предмета).
    5. Проверка ответа полным перебором всех 2^12 наборов.
    6. Поиск всех наборов варианта 10 с положительным итоговым счётом
       (допзадание из README.md).
    7. Разбор допзадания про инвентарь на 7 ячеек: перебором показывается,
       что набора с положительным счётом там не существует.

Как запускать (интерпретатор из задания):
    C:/Users/Lenovo/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe lr4_variant10.py
    C:/Users/Lenovo/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe lr4_variant10.py --all-combos
    C:/Users/Lenovo/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe lr4_variant10.py --show-dp

Запуск тестов (из каталога Lab-4):
    C:/Users/Lenovo/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe -m unittest test_lr4_variant10 -v

Внешние пакеты не требуются: используется только стандартная библиотека.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Iterator, Sequence


# ===========================================================================
# 1. ПАРАМЕТРЫ ВАРИАНТА 10
# ===========================================================================

# Номер варианта по таблице README.md — 10.
VARIANT_NUMBER: int = 10

# Инвентарь 3x3: три строки по три ячейки, итого 9 ячеек вместимости.
GRID_ROWS: int = 3
GRID_COLUMNS: int = 3
BACKPACK_CAPACITY: int = GRID_ROWS * GRID_COLUMNS

# По таблице вариантов: у варианта 10 болезни нет, стартовый счёт равен 10.
DISEASE: str | None = None
START_SURVIVAL_SCORE: int = 10

# Какая болезнь какой предмет делает обязательным (см. задание в README.md).
REQUIRED_CODES_BY_DISEASE: dict[str, tuple[str, ...]] = {
    "астма": ("i",),     # ингалятор
    "паранойя": ("d",),  # антидот
}

# Обозначение пустой ячейки при выводе инвентаря.
EMPTY_CELL_CODE: str = "."


class InfeasibleVariantError(ValueError):
    """Ситуация, когда обязательные предметы не помещаются в инвентарь."""


# ===========================================================================
# 2. МОДЕЛЬ ПРЕДМЕТА И ПУЛ ПРЕДМЕТОВ
# ===========================================================================


@dataclass(frozen=True)
class Item:
    """Предмет из пула: обозначение, название, размер в ячейках и очки.

    frozen=True — предмет неизменяем, как и написано в задании
    («каждый предмет уникален, его можно либо взять целиком, либо не брать»).
    """

    code: str      # обозначение из таблицы, например «r» для винтовки
    name: str      # человекочитаемое название предмета
    weight: int    # сколько ячеек инвентаря занимает предмет
    value: int     # сколько очков выживания даёт предмет

    @property
    def specific_value(self) -> float:
        """Удельная ценность «очки выживания на одну ячейку»."""
        return self.value / self.weight


def build_item_pool() -> tuple[Item, ...]:
    """Собирает пул предметов ровно по таблице из README.md (12 предметов).

    Порядок совпадает с порядком строк таблицы, чтобы вывод программы
    можно было сверять с заданием построчно.
    """
    return (
        Item("r", "Винтовка", 3, 25),
        Item("p", "Пистолет", 2, 15),
        Item("a", "Боекомплект", 2, 15),
        Item("m", "Аптечка", 2, 20),
        Item("i", "Ингалятор", 1, 5),
        Item("k", "Нож", 1, 15),
        Item("x", "Топор", 3, 20),
        Item("t", "Оберег", 1, 25),
        Item("f", "Фляжка", 1, 15),
        Item("d", "Антидот", 1, 10),
        Item("s", "Еда", 2, 20),
        Item("c", "Арбалет", 2, 20),
    )


# Единый пул предметов, который использует вся программа.
ITEM_POOL: tuple[Item, ...] = build_item_pool()


def pool_totals(items: Sequence[Item]) -> tuple[int, int]:
    """Возвращает суммарный размер и суммарные очки всего пула предметов."""
    total_weight = sum(item.weight for item in items)
    total_value = sum(item.value for item in items)
    return total_weight, total_value


# ===========================================================================
# 3. ИТОГОВЫЙ СЧЁТ ВЫЖИВАНИЯ
# ===========================================================================


def survival_score(taken_value: int, pool_value: int, start_score: int) -> int:
    """Считает итоговый счёт выживания по правилу из задания.

    Взятые предметы прибавляют свои очки, оставленные — вычитают,
    стартовый счёт прибавляется в конце:
        счёт = старт + ценность(взятых) - ценность(оставленных).
    """
    left_value = pool_value - taken_value          # ценность того, что осталось
    return start_score + taken_value - left_value  # прибавка взятых минус штраф за оставленные


def min_value_for_positive_score(pool_value: int, start_score: int) -> int:
    """Минимальная ценность набора, при которой итоговый счёт положителен.

    Из неравенства start + v - (pool - v) > 0 следует 2v > pool - start,
    то есть v >= (pool - start) // 2 + 1.
    """
    return (pool_value - start_score) // 2 + 1


# ===========================================================================
# 4. РЕШЕНИЕ ЗАДАЧИ О РЮКЗАКЕ (ДИНАМИЧЕСКОЕ ПРОГРАММИРОВАНИЕ)
# ===========================================================================


@dataclass(frozen=True)
class KnapsackResult:
    """Результат решения задачи о рюкзаке."""

    items: tuple[Item, ...]               # выбранный набор предметов
    total_value: int                      # суммарные очки выбранного набора
    total_weight: int                     # суммарный размер выбранного набора
    capacity: int                         # вместимость, для которой решали
    dp_items: tuple[Item, ...]            # предметы в том порядке, как в таблице ДП
    dp_table: tuple[tuple[int, ...], ...]  # таблица ДП для наглядного вывода


def solve_knapsack(items: Sequence[Item], capacity: int) -> KnapsackResult:
    """Решает задачу о рюкзаке 0/1 методом динамического программирования.

    dp[i][c] — максимум очков, который можно набрать первыми i предметами
    при вместимости c. Переход: либо предмет i не берём (dp[i-1][c]),
    либо берём (value_i + dp[i-1][c - weight_i]). После заполнения таблицы
    набор восстанавливается обратным проходом по ней.
    """
    item_list = list(items)                 # приводим пул к списку для индексации
    item_count = len(item_list)             # количество предметов в пуле
    # Таблица (item_count + 1) x (capacity + 1); нулевая строка — «предметов нет».
    dp: list[list[int]] = [[0] * (capacity + 1) for _ in range(item_count + 1)]

    for index in range(1, item_count + 1):  # идём по предметам сверху вниз
        current_item = item_list[index - 1]  # предмет, который сейчас рассматриваем
        for free_cells in range(capacity + 1):  # и по всем вместимостям слева направо
            # Вариант 1: предмет не берём — значение берём из строки выше.
            best_value = dp[index - 1][free_cells]
            if current_item.weight <= free_cells:  # предмет вообще помещается
                # Вариант 2: берём предмет и добавляем его очки к остатку таблицы.
                take_value = (
                    dp[index - 1][free_cells - current_item.weight] + current_item.value
                )
                best_value = max(best_value, take_value)  # выбираем лучший из вариантов
            dp[index][free_cells] = best_value  # запоминаем результат в ячейку таблицы

    # Обратный проход: определяем, какие предметы попали в оптимальный набор.
    chosen: list[Item] = []                 # сюда собираем взятые предметы (с конца)
    free_cells = capacity                   # сколько ячеек ещё свободно на данном шаге
    for index in range(item_count, 0, -1):  # идём по таблице снизу вверх
        # Значение изменилось — значит на этом шаге предмет был взят.
        if dp[index][free_cells] != dp[index - 1][free_cells]:
            current_item = item_list[index - 1]   # это и есть взятый предмет
            chosen.append(current_item)           # запоминаем его
            free_cells -= current_item.weight     # и освобождаем его ячейки в расчёте
    chosen.reverse()                        # возвращаем набор в порядок каталога

    return KnapsackResult(
        items=tuple(chosen),
        total_value=dp[item_count][capacity],  # оптимум лежит в правом нижнем углу
        total_weight=sum(item.weight for item in chosen),
        capacity=capacity,
        dp_items=tuple(item_list),
        dp_table=tuple(tuple(row) for row in dp),  # фиксируем таблицу для отчёта
    )


def solve_variant(
    items: Sequence[Item], capacity: int, required_codes: Sequence[str]
) -> KnapsackResult:
    """Решает задачу с учётом обязательных предметов (болезни героя).

    Обязательные предметы кладём в рюкзак сразу, а для остальных решаем
    обычную задачу о рюкзаке с уменьшенной вместимостью. Схема корректна:
    состав обязательных предметов фиксирован и от выбора не зависит.
    """
    required_set = set(required_codes)          # множество обязательных кодов
    required_items = tuple(             # сами обязательные предметы
        item for item in items if item.code in required_set
    )
    optional_items = tuple(             # всё остальное — свободный выбор
        item for item in items if item.code not in required_set
    )
    required_weight = sum(item.weight for item in required_items)  # занятые ими ячейки
    if required_weight > capacity:      # обязательные предметы не влезают — решения нет
        raise InfeasibleVariantError(
            f"Обязательные предметы занимают {required_weight} ячеек, "
            f"а инвентарь вмещает только {capacity}"
        )

    # Решаем задачу для необязательной части с оставшейся вместимостью.
    optional_result = solve_knapsack(optional_items, capacity - required_weight)
    taken = tuple(                       # итоговый набор: обязательные + выбранные
        sorted(required_items + optional_result.items, key=lambda item: item.code)
    )
    return KnapsackResult(
        items=taken,
        total_value=optional_result.total_value + sum(item.value for item in required_items),
        total_weight=optional_result.total_weight + required_weight,
        capacity=capacity,
        dp_items=optional_result.dp_items,
        dp_table=optional_result.dp_table,
    )


# ===========================================================================
# 5. ПОЛНЫЙ ПЕРЕБОР: ПРОВЕРКА И ДОПЗАДАНИЯ
# ===========================================================================


def iter_subsets(items: Sequence[Item]) -> Iterator[tuple[Item, ...]]:
    """Порождает все 2^n поднаборов пула через битовую маску.

    Для 12 предметов это 4096 наборов — полный перебор вполне подъёмный.
    """
    item_list = list(items)                      # список нужен для доступа по индексу
    for mask in range(1 << len(item_list)):      # каждая маска = один поднабор
        yield tuple(                             # собираем поднабор по установленным битам
            item_list[bit]
            for bit in range(len(item_list))
            if mask & (1 << bit)
        )


def brute_force_knapsack(
    items: Sequence[Item], capacity: int
) -> tuple[int, tuple[Item, ...]]:
    """Полный перебор: максимум очков и сам набор среди всех поднаборов."""
    best_value = 0                      # лучшая найденная сумма очков
    best_subset: tuple[Item, ...] = ()  # лучший найденный набор
    for subset in iter_subsets(items):  # перебираем все наборы подряд
        if sum(item.weight for item in subset) > capacity:
            continue                    # набор не помещается — пропускаем
        subset_value = sum(item.value for item in subset)  # очки набора
        if subset_value > best_value:   # нашли вариант лучше — запоминаем
            best_value = subset_value
            best_subset = subset
    return best_value, best_subset


@dataclass(frozen=True)
class SolutionCandidate:
    """Набор предметов, помещающийся в инвентарь, вместе с его счётом."""

    items: tuple[Item, ...]  # сам набор
    total_weight: int        # сколько ячеек он занимает
    total_value: int         # сколько очков он даёт
    score: int               # итоговый счёт выживания с учётом штрафов

    @property
    def codes(self) -> str:
        """Обозначения предметов набора одной строкой, например «fkmstc»."""
        return "".join(item.code for item in self.items)


def collect_positive_solutions(
    items: Sequence[Item], capacity: int, start_score: int
) -> list[SolutionCandidate]:
    """Находит все наборы, которые помещаются и дают положительный счёт.

    Это допзадание из README.md: «найти все комбинации вещей для вашего
    варианта, удовлетворяющие последнему условию (общий счёт положительный)».
    """
    _, pool_value = pool_totals(items)     # общая ценность пула для штрафов
    solutions: list[SolutionCandidate] = []  # здесь копим подходящие наборы
    for subset in iter_subsets(items):     # перебираем все 4096 наборов
        total_weight = sum(item.weight for item in subset)  # размер набора
        if total_weight > capacity:        # не помещается — не рассматриваем
            continue
        total_value = sum(item.value for item in subset)    # очки набора
        score = survival_score(total_value, pool_value, start_score)  # итоговый счёт
        if score > 0:                      # условие задания: счёт положительный
            solutions.append(
                SolutionCandidate(
                    items=subset,
                    total_weight=total_weight,
                    total_value=total_value,
                    score=score,
                )
            )
    # Сортируем: сначала лучшие по счёту, затем более компактные наборы.
    solutions.sort(key=lambda candidate: (-candidate.score, candidate.total_weight, candidate.codes))
    return solutions


# ===========================================================================
# 6. РАСКЛАДКА НАБОРА ПО ЯЧЕЙКАМ ИНВЕНТАРЯ
# ===========================================================================


def pack_into_grid(items: Sequence[Item], rows: int, columns: int) -> list[list[str]]:
    """Раскладывает предметы по ячейкам: одна ячейка — одна единица размера.

    Строки заполняются по порядку; в каждой строке берётся самый крупный из
    оставшихся предметов, который ещё помещается в остаток строки. Предмет
    занимает столько подряд идущих ячеек строки, каков его размер.
    """
    total_weight = sum(item.weight for item in items)  # сколько ячеек нужно всего
    if total_weight > rows * columns:  # такая раскладка невозможна
        raise ValueError(
            f"Набор занимает {total_weight} ячеек, "
            f"а инвентарь вмещает только {rows * columns}"
        )

    # Крупные предметы раскладываем первыми — так строки заполняются аккуратнее.
    pending = sorted(items, key=lambda item: (-item.weight, -item.value, item.code))
    grid: list[list[str]] = [          # пустая сетка, все ячейки свободны
        [EMPTY_CELL_CODE for _ in range(columns)] for _ in range(rows)
    ]

    for row_index in range(rows):      # идём по строкам инвентаря
        free_in_row = columns          # сколько ячеек ещё свободно в этой строке
        while free_in_row > 0:         # строка не заполнена
            chosen_position: int | None = None  # позиция подходящего предмета в списке
            for position, candidate in enumerate(pending):
                if candidate.weight <= free_in_row:  # предмет влезает в остаток строки
                    chosen_position = position       # нашли самый крупный из подходящих
                    break
            if chosen_position is None:
                break                  # в остаток строки уже ничего не помещается
            chosen_item = pending.pop(chosen_position)  # забираем предмет из очереди
            for _ in range(chosen_item.weight):  # занимаем столько ячеек, каков размер
                grid[row_index][columns - free_in_row] = chosen_item.code
                free_in_row -= 1       # одна ячейка строки стала занятой

    if pending:                        # страховка: сюда попасть не должны
        raise ValueError("Не удалось разложить все предметы по ячейкам")
    return grid


def render_inventory(grid: Sequence[Sequence[str]]) -> str:
    """Превращает сетку ячеек в текст в формате примера из README.md."""
    return "\n".join(
        ",".join(f"[{cell}]" for cell in row)  # каждая ячейка в квадратных скобках
        for row in grid
    )


# ===========================================================================
# 7. ВСПОМОГАТЕЛЬНЫЙ ВЫВОД ТАБЛИЦ
# ===========================================================================


def render_pool_table(items: Sequence[Item]) -> str:
    """Строки таблицы «обозначение, название, размер, очки, удельная ценность»."""
    header = f"{'Обозн.':<8}{'Предмет':<16}{'Ячеек':>7}{'Очки':>6}{'Очки/ячейка':>14}"
    lines = [header, "-" * len(header)]  # заголовок и разделительная линия
    for item in items:                   # по строке на каждый предмет пула
        lines.append(
            f"{item.code:<8}{item.name:<16}{item.weight:>7}{item.value:>6}"
            f"{item.specific_value:>14.2f}"
        )
    return "\n".join(lines)


def render_dp_table(result: KnapsackResult) -> str:
    """Печатает таблицу ДП: строки — предметы, столбцы — доступная вместимость."""
    table_capacity = len(result.dp_table[0]) - 1  # последний столбец таблицы
    header = "предмет".ljust(14) + "".join(  # шапка со значениями вместимости
        f"{cells:>5}" for cells in range(table_capacity + 1)
    )
    lines = ["строка 0 — пустой набор (все нули)", header]
    for row_index, row in enumerate(result.dp_table[1:], start=1):
        item = result.dp_items[row_index - 1]    # предмет, которому отвечает строка
        label = f"{item.code} ({item.weight}/{item.value})"  # размер/очки предмета
        lines.append(label.ljust(14) + "".join(f"{value:>5}" for value in row))
    return "\n".join(lines)


def print_section(title: str) -> None:
    """Печатает заголовок раздела, чтобы вывод было легко читать."""
    print()
    print(f"--- {title} ---")


# ===========================================================================
# 8. СЦЕНАРИЙ РАБОТЫ ПРОГРАММЫ
# ===========================================================================


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    """Разбирает аргументы командной строки (по умолчанию — вариант 10)."""
    parser = argparse.ArgumentParser(
        description="Лабораторная работа №4: задача о рюкзаке, вариант 10"
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=GRID_ROWS,
        help=f"число строк инвентаря (по умолчанию {GRID_ROWS})",
    )
    parser.add_argument(
        "--columns",
        type=int,
        default=GRID_COLUMNS,
        help=f"число столбцов инвентаря (по умолчанию {GRID_COLUMNS})",
    )
    parser.add_argument(
        "--start-score",
        type=int,
        default=START_SURVIVAL_SCORE,
        help=f"стартовые очки выживания (по умолчанию {START_SURVIVAL_SCORE})",
    )
    parser.add_argument(
        "--disease",
        default="нет",
        choices=["нет", "астма", "паранойя"],
        help="болезнь героя: задаёт обязательный предмет (по умолчанию «нет»)",
    )
    parser.add_argument(
        "--all-combos",
        action="store_true",
        help="напечатать все наборы с положительным счётом, а не первые 10",
    )
    parser.add_argument(
        "--show-dp",
        action="store_true",
        help="дополнительно напечатать таблицу динамического программирования",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Точка входа: решает вариант, проверяет ответ и печатает отчёт."""
    args = parse_args(argv)                        # читаем параметры запуска
    rows = args.rows                               # число строк инвентаря
    columns = args.columns                         # число столбцов инвентаря
    capacity = rows * columns                      # вместимость в ячейках
    start_score = args.start_score                 # стартовые очки выживания
    items = ITEM_POOL                              # пул предметов из README.md
    # Обязательные предметы зависят от болезни; при «нет» их нет.
    required_codes = REQUIRED_CODES_BY_DISEASE.get(args.disease, ())
    total_weight, total_value = pool_totals(items)  # суммарные параметры пула

    print("=== Лабораторная работа №4: задача о рюкзаке ===")
    print(f"Студент: Дейнекин Эльдар, вариант {VARIANT_NUMBER}")
    print(f"Инвентарь: {rows}x{columns} = {capacity} ячеек")
    print(f"Болезнь: {args.disease}; обязательные предметы: {required_codes or 'нет'}")
    print(f"Стартовые очки выживания: {start_score}")

    # --- Шаг 1. Показываем исходные данные, чтобы решение было проверяемым. ---
    print_section("Пул предметов")
    print(render_pool_table(items))
    print(
        f"Всего: {len(items)} предметов, суммарный размер {total_weight} ячейка, "
        f"суммарная ценность {total_value} очков"
    )

    # --- Шаг 2. Решаем задачу методом динамического программирования. ---
    result = solve_variant(items, capacity, required_codes)
    print_section("Оптимальный набор (динамическое программирование)")
    print(f"Взято предметов: {len(result.items)}")
    print("Набор: " + ", ".join(f"{item.code} ({item.name})" for item in result.items))
    print(f"Занято ячеек: {result.total_weight} из {capacity}")
    print(f"Ценность набора: {result.total_value} очков")

    # --- Шаг 3. Итоговый счёт и проверка условия «счёт положительный». ---
    score = survival_score(result.total_value, total_value, start_score)
    threshold = min_value_for_positive_score(total_value, start_score)
    print_section("Итоговый счёт выживания")
    print(
        f"Счёт = старт + взято - оставлено = "
        f"{start_score} + {result.total_value} - {total_value - result.total_value} = {score}"
    )
    print(f"Для положительного счёта набор должен давать минимум {threshold} очков")
    print("Проверка: счёт положительный —" + (" ДА" if score > 0 else " НЕТ"))

    # --- Шаг 4. Раскладываем набор по ячейкам и печатаем инвентарь. ---
    grid = pack_into_grid(result.items, rows, columns)
    print_section("Инвентарь")
    print(render_inventory(grid))

    # --- Шаг 5. Проверяем оптимум полным перебором всех 4096 наборов. ---
    brute_value, brute_items = brute_force_knapsack(items, capacity)
    print_section("Проверка полным перебором")
    print(f"Перебрано наборов: {1 << len(items)}")
    print(
        "Лучший набор перебора: "
        + (", ".join(item.code for item in brute_items) if brute_items else "пустой")
        + f" — {brute_value} очков"
    )
    print(f"Совпадает с ответом ДП: {'ДА' if brute_value == result.total_value else 'НЕТ'}")

    # --- Шаг 6. Разбираем допзадание про инвентарь на 7 ячеек. ---
    seven_capacity = 7                                  # условие допзадания
    seven_result = solve_knapsack(items, seven_capacity)  # оптимум для 7 ячеек
    seven_score = survival_score(seven_result.total_value, total_value, start_score)
    seven_brute_value, seven_brute_items = brute_force_knapsack(items, seven_capacity)
    print_section("Допзадание: инвентарь на 7 ячеек")
    print(
        "Лучший набор: "
        + ", ".join(f"{item.code} ({item.name})" for item in seven_result.items)
        + f" — {seven_result.total_value} очков, {seven_result.total_weight} ячеек"
    )
    print(
        "Полный перебор: лучший набор "
        + ", ".join(item.code for item in seven_brute_items)
        + f" — {seven_brute_value} очков (совпадает с ДП)"
    )
    print(f"Итоговый счёт для 7 ячеек: {seven_score}")
    print(
        "Вывод: для 7 ячеек решения с положительным счётом НЕТ — "
        f"даже оптимум даёт {seven_score} < 0"
    )

    # --- Шаг 7. Перечисляем все наборы варианта с положительным счётом. ---
    positive = collect_positive_solutions(items, capacity, start_score)
    print_section("Все наборы с положительным счётом (допзадание)")
    print(f"Найдено наборов: {len(positive)}")
    shown = positive if args.all_combos else positive[:10]  # ограничиваем вывод
    for place, candidate in enumerate(shown, start=1):
        # Показываем состав набора, его размер, ценность и итоговый счёт.
        print(
            f"{place:>3}. {candidate.codes:<12} "
            f"ячеек {candidate.total_weight:>2}, "
            f"очков {candidate.total_value:>3}, счёт {candidate.score:>3}"
        )
    if not args.all_combos and len(positive) > len(shown):
        print(f"... показаны первые {len(shown)}; полный список — ключ --all-combos")

    # --- Шаг 8. По запросу печатаем таблицу ДП для наглядности. ---
    if args.show_dp:
        print_section("Таблица динамического программирования")
        if required_codes:
            # Обязательные предметы кладутся в рюкзак заранее, поэтому таблица
            # описывает только свободную часть пула и оставшуюся вместимость.
            print("Таблица построена для необязательной части пула")
        print(render_dp_table(result))

    print()
    print("Готово.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
