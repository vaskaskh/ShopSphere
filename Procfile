web: flask --app app db upgrade && flask --app app seed --if-empty && gunicorn wsgi:app --workers 2 --threads 4 --timeout 60 --bind 0.0.0.0:$PORT
