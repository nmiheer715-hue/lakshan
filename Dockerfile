FROM python:3.12-slim

# No pip installs: Lakshan uses only the Python standard library.
WORKDIR /srv
COPY app ./app
ENV PYTHONUNBUFFERED=1 PORT=8000 LAKSHAN_DATA=/srv/data/intakes.json
EXPOSE 8000
CMD ["python", "-m", "app.server"]
