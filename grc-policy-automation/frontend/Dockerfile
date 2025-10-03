FROM node:20-alpine AS build
WORKDIR /app
COPY package.json /app/
RUN npm install
COPY ./src /app/src
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]
