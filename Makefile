.PHONY: install test replay eval seed backend frontend

# Install both halves of the app.
install:
	$(MAKE) -C backend install
	cd frontend && bun install

# Backend helpers (see backend/Makefile for the full list).
seed:
	$(MAKE) -C backend seed

test:
	$(MAKE) -C backend test

replay:
	$(MAKE) -C backend replay

eval:
	$(MAKE) -C backend eval

# Run the two dev servers in separate terminals.
backend:
	$(MAKE) -C backend run

frontend:
	cd frontend && bun run dev
