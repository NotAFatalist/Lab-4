"""Модульные тесты для решения лабораторной работы №4 (вариант 10).

Тесты используют только стандартную библиотеку (unittest) и проверяют:
    * соответствие каталога предметов таблице из README.md;
    * корректность динамического программирования (сверка с перебором);
    * формулу итогового счёта выживания;
    * работу обязательных предметов (болезни), хотя у варианта 10 их нет;
    * итоги допзаданий: 7 ячеек и все наборы с положительным счётом;
    * раскладку предметов по ячейкам инвентаря.

Запуск из каталога Lab-4:
    .../python.exe -m unittest test_lr4_variant10 -v
"""

import unittest

import lr4_variant10 as lab


class VariantParametersTest(unittest.TestCase):
    """Проверки параметров варианта 10 из таблицы README.md."""

    def test_variant_number(self) -> None:
        """Вариант должен быть десятым."""
        self.assertEqual(lab.VARIANT_NUMBER, 10)

    def test_capacity_is_nine_cells(self) -> None:
        """Инвентарь 3x3 должен давать 9 ячеек вместимости."""
        self.assertEqual(lab.BACKPACK_CAPACITY, 9)
        self.assertEqual(lab.GRID_ROWS * lab.GRID_COLUMNS, 9)

    def test_disease_and_start_score(self) -> None:
        """У варианта 10 болезни нет, стартовый счёт равен 10."""
        self.assertIsNone(lab.DISEASE)
        self.assertEqual(lab.START_SURVIVAL_SCORE, 10)
        self.assertEqual(lab.REQUIRED_CODES_BY_DISEASE.get("нет", ()), ())

    def test_pool_matches_readme(self) -> None:
        """Пул содержит 12 предметов с суммарными 21 ячейкой и 205 очками."""
        self.assertEqual(len(lab.ITEM_POOL), 12)
        self.assertEqual(lab.pool_totals(lab.ITEM_POOL), (21, 205))
        self.assertEqual(len({item.code for item in lab.ITEM_POOL}), 12)

    def test_known_item_values(self) -> None:
        """Отрицательные или нулевые параметры предметов недопустимы."""
        for item in lab.ITEM_POOL:
            self.assertGreater(item.weight, 0, item.code)
            self.assertGreater(item.value, 0, item.code)


class KnapsackTest(unittest.TestCase):
    """Проверки метода динамического программирования."""

    def test_variant10_optimum(self) -> None:
        """Оптимум для 9 ячеек — 115 очков на наборе m, s, c, t, k, f."""
        result = lab.solve_knapsack(lab.ITEM_POOL, lab.BACKPACK_CAPACITY)
        self.assertEqual(result.total_value, 115)
        self.assertEqual(result.total_weight, 9)
        self.assertEqual({item.code for item in result.items}, {"m", "s", "c", "t", "k", "f"})

    def test_dp_matches_brute_force(self) -> None:
        """Ответ ДП обязан совпадать с полным перебором всех наборов."""
        for capacity in range(0, 22):  # проверяем все вместимости от 0 до 21
            with self.subTest(capacity=capacity):
                result = lab.solve_knapsack(lab.ITEM_POOL, capacity)
                brute_value, brute_items = lab.brute_force_knapsack(lab.ITEM_POOL, capacity)
                self.assertEqual(result.total_value, brute_value)
                # Найденный набор должен помещаться и давать ту же ценность.
                self.assertLessEqual(result.total_weight, capacity)
                self.assertEqual(sum(item.value for item in result.items), result.total_value)
                self.assertLessEqual(
                    sum(item.weight for item in brute_items), capacity
                )

    def test_empty_pool(self) -> None:
        """Для пустого пула решение нулевое."""
        result = lab.solve_knapsack([], 9)
        self.assertEqual(result.items, ())
        self.assertEqual(result.total_value, 0)
        self.assertEqual(result.total_weight, 0)

    def test_zero_capacity(self) -> None:
        """При нулевой вместимости ничего взять нельзя."""
        result = lab.solve_knapsack(lab.ITEM_POOL, 0)
        self.assertEqual(result.items, ())
        self.assertEqual(result.total_value, 0)

    def test_required_item_is_forced(self) -> None:
        """При астме ингалятор, при паранойе антидот входят в набор всегда."""
        for disease, code in (("астма", "i"), ("паранойя", "d")):
            with self.subTest(disease=disease):
                result = lab.solve_variant(
                    lab.ITEM_POOL, lab.BACKPACK_CAPACITY, lab.REQUIRED_CODES_BY_DISEASE[disease]
                )
                self.assertIn(code, {item.code for item in result.items})

    def test_required_item_over_capacity(self) -> None:
        """Если обязательный предмет не влезает, должно быть исключение."""
        with self.assertRaises(lab.InfeasibleVariantError):
            lab.solve_variant(lab.ITEM_POOL, 0, ("i",))


class ScoreTest(unittest.TestCase):
    """Проверки формулы итогового счёта выживания."""

    def test_positive_threshold(self) -> None:
        """Из 205 очков пула и старта 10 положительный счёт начинается с 98."""
        self.assertEqual(lab.min_value_for_positive_score(205, 10), 98)
        self.assertEqual(lab.survival_score(97, 205, 10), -1)
        self.assertEqual(lab.survival_score(98, 205, 10), 1)

    def test_best_solution_score(self) -> None:
        """Оптимальный набор варианта 10 даёт 35 очков выживания."""
        result = lab.solve_knapsack(lab.ITEM_POOL, lab.BACKPACK_CAPACITY)
        self.assertEqual(lab.survival_score(result.total_value, 205, 10), 35)

    def test_score_symmetric_bounds(self) -> None:
        """Ничего не взяли — счёт 10 - 205; взяли всё — счёт 10 + 205."""
        self.assertEqual(lab.survival_score(0, 205, 10), -195)
        self.assertEqual(lab.survival_score(205, 205, 10), 215)


class PositiveSolutionsTest(unittest.TestCase):
    """Проверки допзаданий: 7 ячеек и перечень наборов с положительным счётом."""

    def test_all_candidates_fit_and_are_positive(self) -> None:
        """Каждый найденный набор помещается и действительно даёт счёт > 0."""
        solutions = lab.collect_positive_solutions(lab.ITEM_POOL, 9, 10)
        self.assertTrue(solutions)
        for candidate in solutions:
            self.assertLessEqual(candidate.total_weight, 9)
            self.assertGreater(candidate.score, 0)
            # Ценность набора не ниже порога из формулы.
            self.assertGreaterEqual(candidate.total_value, 98)
        # Найденный перебором лучший набор обязан быть первым в списке.
        self.assertEqual(solutions[0].total_value, 115)
        self.assertEqual(solutions[0].score, 35)

    def test_seven_cells_have_no_positive_solution(self) -> None:
        """Для 7 ячеек наборов с положительным счётом не существует вовсе."""
        self.assertEqual(lab.collect_positive_solutions(lab.ITEM_POOL, 7, 10), [])
        best_value, _ = lab.brute_force_knapsack(lab.ITEM_POOL, 7)
        self.assertEqual(best_value, 95)
        self.assertLess(lab.survival_score(best_value, 205, 10), 0)

    def test_solution_codes_are_unique(self) -> None:
        """В одном наборе не может быть двух одинаковых предметов."""
        for candidate in lab.collect_positive_solutions(lab.ITEM_POOL, 9, 10)[:50]:
            self.assertEqual(len(candidate.codes), len(set(candidate.codes)))


class InventoryLayoutTest(unittest.TestCase):
    """Проверки раскладки набора по ячейкам инвентаря."""

    def test_best_solution_fills_grid(self) -> None:
        """Оптимальный набор занимает все 9 ячеек сетки 3x3."""
        result = lab.solve_knapsack(lab.ITEM_POOL, lab.BACKPACK_CAPACITY)
        grid = lab.pack_into_grid(result.items, 3, 3)
        filled = sum(1 for row in grid for cell in row if cell != lab.EMPTY_CELL_CODE)
        self.assertEqual(filled, 9)
        self.assertEqual(len(grid), 3)
        self.assertTrue(all(len(row) == 3 for row in grid))

    def test_overflow_raises(self) -> None:
        """Набор больше инвентаря разложить нельзя."""
        with self.assertRaises(ValueError):
            lab.pack_into_grid(lab.ITEM_POOL, 2, 2)

    def test_render_format(self) -> None:
        """Вывод инвентаря повторяет формат примера из README.md."""
        grid = [["r", "r", "r"], ["c", "c", "t"], ["m", "m", "k"]]
        self.assertEqual(
            lab.render_inventory(grid),
            "[r],[r],[r]\n[c],[c],[t]\n[m],[m],[k]",
        )

    def test_single_item_layout(self) -> None:
        """Один трёхъячеечный предмет занимает целую строку."""
        rifle = lab.ITEM_POOL[0]
        self.assertEqual(rifle.code, "r")
        grid = lab.pack_into_grid([rifle], 3, 3)
        self.assertEqual(grid[0], ["r", "r", "r"])
        self.assertEqual(grid[1], [".", ".", "."])
        self.assertEqual(grid[2], [".", ".", "."])


if __name__ == "__main__":
    unittest.main(verbosity=2)
