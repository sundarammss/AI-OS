FROM node:26-bookworm-slim

RUN npm install --global pnpm@12.23.0
WORKDIR /app

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .

CMD ["pnpm", "run", "dev", "--host", "0.0.0.0", "--strictPort"]
