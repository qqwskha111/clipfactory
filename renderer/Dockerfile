FROM node:20-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium fonts-dejavu-core fonts-noto-color-emoji && rm -rf /var/lib/apt/lists/*
ENV CHROME=/usr/bin/chromium
WORKDIR /app
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN mkdir -p /app/out
EXPOSE 3001
CMD ["node", "server.mjs"]
