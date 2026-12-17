# Makefile for A-Maze-ing

install:
	pip3 install flake8 mypy

run:
	python3 a_maze_ing.py config.txt

export:
	python3 a_maze_ing.py config.txt --export-only

test:
	python3 -m unittest discover -s tests -v

clean:
	rm -rf __pycache__ mazegen/__pycache__ tests/__pycache__ build dist *.pyc maze.txt .mypy_cache mazegen.egg-info

debug:
	python3 -m pdb a_maze_ing.py config.txt

lint:
	python3 -m flake8 a_maze_ing.py mazegen tests
	python3 -m mypy a_maze_ing.py mazegen tests --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

build:
	python3 setup.py sdist bdist_wheel

.PHONY: install run export test clean lint build debug
