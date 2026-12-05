import type { NextConfig } from "next";

// In dev, Next proxies API/media calls to the FastAPI backend so the browser
// only ever talks to one origin. Override BACKEND_URL for a remote backend.
const backendUrl = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backendUrl}/api/:path*` },
      { source: "/media/:path*", destination: `${backendUrl}/media/:path*` },
    ];
  },
};

export default nextConfig;
