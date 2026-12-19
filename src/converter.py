import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple
from lark import Lark, Transformer, UnexpectedInput
from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR = r"""
    start: (const_def | value)*
    const_def: "let" NAME "=" value ";"
    ?value: NUMBER        -> number
          | STRING        -> string
          | array
          | dict
          | const_ref
    const_ref: ".[" NAME "]."
    array: "{" (value ".")* "}"
    dict: "begin" dict_pair* "end"
    dict_pair: NAME ":" value ";"
    NAME: /[a-z][a-z0-9_]*/
    NUMBER: /\d+/
    STRING: /q\([^)]*\)/
    %import common.WS
    %ignore WS
"""

STRING_PREFIX_LEN = 2
STRING_SUFFIX_LEN = 1
TAG_ROOT = "config"
TAG_DICT = "dict"
TAG_ITEM = "item"
TAG_ARRAY = "array"


class ConfigTransformer(Transformer):
    """Преобразует дерево разбора Lark в структуры данных Python."""

    def __init__(self):
        """Инициализирует таблицу констант."""
        super().__init__()
        self.constants: Dict[str, Any] = {}

    def start(self, items):
        """Возвращает последнее значение конфигурации."""
        values = [item for item in items if item is not None]
        return values[-1] if values else {}

    def const_def(self, items):
        """Сохраняет значение объявленной константы."""
        name = str(items[0])
        self.constants[name] = items[1]

    def const_ref(self, items):
        """Подставляет значение ранее объявленной константы."""
        name = str(items[0])
        if name not in self.constants:
            raise ValueError(f"Неизвестная константа: '{name}'.")
        return self.constants[name]

    def number(self, items):
        """Преобразует токен числа в int."""
        return int(items[0])

    def string(self, items):
        """Извлекает текст строки из конструкции q(...)."""
        raw = str(items[0])
        return raw[STRING_PREFIX_LEN:-STRING_SUFFIX_LEN]

    def array(self, items):
        """Собирает элементы массива в список."""
        return list(items)

    def dict_pair(self, items):
        """Формирует пару ключ-значение для словаря."""
        return str(items[0]), items[1]

    def dict(self, items):
        """Собирает пары ключ-значение в словарь."""
        return dict(items)


def build_xml_element(parent, data, tag):
    """Рекурсивно строит XML-дерево из структур данных Python."""
    if isinstance(data, dict):
        node = ET.SubElement(parent, tag)
        for key, val in data.items():
            build_xml_element(node, val, key)
    elif isinstance(data, list):
        node = ET.SubElement(parent, tag)
        for elem in data:
            build_xml_element(node, elem, TAG_ITEM)
    else:
        node = ET.SubElement(parent, tag)
        node.text = str(data)


def convert_to_xml(text):
    """Парсит текст конфигурации и возвращает отформатированный XML."""
    parser = Lark(GRAMMAR, parser="lalr")
    tree = parser.parse(text)
    try:
        data = ConfigTransformer().transform(tree)
    except VisitError as exc:
        if isinstance(exc.orig_exc, ValueError):
            raise exc.orig_exc from None
        raise
    root = ET.Element(TAG_ROOT)
    build_xml_element(root, data,
                       TAG_DICT if isinstance(data, dict) else TAG_ITEM)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode")


def main():
    """Читает конфигурацию из stdin и выводит XML в stdout."""
    source = sys.stdin.read()
    try:
        xml_output = convert_to_xml(source)
        sys.stdout.write(xml_output + "\n")
        return 0
    except (UnexpectedInput, ValueError) as exc:
        sys.stderr.write(f"Синтаксическая ошибка: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
