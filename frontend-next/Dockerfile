# ───────────────────────────────────────────────────────
#  IELTSApp Frontend – multi-stage Docker build
# ───────────────────────────────────────────────────────
#  Node 22 Alpine · Next.js 16 (standalone output)
# ───────────────────────────────────────────────────────

# ── Stage 1: deps ────────────────────────────────────
FROM node:22-alpine AS deps

WORKDIR /app

# Install dependencies only (layer caching)
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

# ── Stage 2: builder ─────────────────────────────────
FROM node:22-alpine AS builder

WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY . .

# Build-time env vars (NEXT_PUBLIC_* are baked into the bundle)
# These can be overridden at build time via --build-arg
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY

ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
ENV NEXT_PUBLIC_SUPABASE_URL=$NEXT_PUBLIC_SUPABASE_URL
ENV NEXT_PUBLIC_SUPABASE_ANON_KEY=$NEXT_PUBLIC_SUPABASE_ANON_KEY

# Enable standalone output for minimal production image
ENV NEXT_TELEMETRY_DISABLED=1

RUN npm run build


# ── Stage 3: runner ──────────────────────────────────
FROM node:22-alpine AS runner

LABEL maintainer="IELTSApp Team"
LABEL description="IELTS Reading Coach – Next.js Frontend"

WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Create non-root user
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copy the standalone build output
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
# Uncomment if you add a public/ directory with static assets:
# COPY --from=builder /app/public ./public

# Set correct ownership
RUN chown -R nextjs:nodejs /app

USER nextjs

EXPOSE 3000

ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:3000/ || exit 1

CMD ["node", "server.js"]
