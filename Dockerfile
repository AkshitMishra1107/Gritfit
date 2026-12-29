FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY web ./web
COPY run.py ./run.py
RUN useradd --create-home gritfit && mkdir /app/data && chown gritfit:gritfit /app/data
USER gritfit
ENV GRITFIT_DB=/app/data/gritfit.sqlite
EXPOSE 8000
CMD ["python", "run.py", "--host", "0.0.0.0"]
