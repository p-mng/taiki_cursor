build:
	python3 build.py

install:
	cp -r --no-preserve=ownership dist/taiki_cursor /usr/share/icons/
	cp -r --no-preserve=ownership dist/taiki_cursor_shadow /usr/share/icons/
	cp -r --no-preserve=ownership dist/taiki_cursor_black /usr/share/icons/
	cp -r --no-preserve=ownership dist/taiki_cursor_black_shadow /usr/share/icons/
