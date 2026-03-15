FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# تثبيت متطلبات GIS و PostgreSQL
RUN apt-get update \
    && apt-get install -y binutils libproj-dev gdal-bin python3-gdal \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install -r requirements.txt

# التعديل هنا: النقطة تعني نسخ كل محتويات المجلد الحالي
COPY . /app/