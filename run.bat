@echo off
python -m unittest discover -s tests
type examples\server.conf | python -m src.converter
pause