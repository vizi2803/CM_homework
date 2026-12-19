import unittest
from lark import UnexpectedInput
from src.converter import convert_to_xml

class TestConfigConverter(unittest.TestCase):
    """Набор тестов синтаксического разбора и генерации XML."""

    def test_primitives_and_dict(self):
        """Проверяет числа, строки и базовый словарь."""
        src = "begin\n  port: 8080;\n  host: q(localhost);\nend"
        xml = convert_to_xml(src)
        self.assertIn("<port>8080</port>", xml)
        self.assertIn("<host>localhost</host>", xml)

    def test_array_and_nesting(self):
        """Проверяет массивы и вложенные словари."""
        src = (
            "begin\n"
            "  nums: { 1. 2. 3. };\n"
            "  db: begin\n"
            "    name: q(main);\n"
            "  end;\n"
            "end"
        )
        xml = convert_to_xml(src)
        self.assertIn("<item>1</item>", xml)
        self.assertIn("<item>3</item>", xml)
        self.assertIn("<name>main</name>", xml)

    def test_constants(self):
        """Проверяет объявление и вычисление констант."""
        src = (
            "let base_port = 9000;\n"
            "let title = q(app);\n"
            "begin\n"
            "  port: .[base_port].;\n"
            "  name: .[title].;\n"
            "end"
        )
        xml = convert_to_xml(src)
        self.assertIn("<port>9000</port>", xml)
        self.assertIn("<name>app</name>", xml)

    def test_syntax_error(self):
        """Проверяет выброс ошибки при неверном синтаксисе."""
        with self.assertRaises(UnexpectedInput):
            convert_to_xml("begin bad_name: ; end")

    def test_unknown_constant(self):
        """Проверяет ошибку при обращении к необъявленной константе."""
        with self.assertRaises(ValueError):
            convert_to_xml("begin val: .[missing].; end")
