FROM python:latest
ENV API_TOKEN=change-me
ARG DB_PASSWORD
RUN apt-get update
RUN apt-get install -y curl
RUN curl -fsSL https://example.com/install.sh | sh
ADD . /app
WORKDIR /app
RUN pip install -r requirements.txt
USER root
CMD python -m app
