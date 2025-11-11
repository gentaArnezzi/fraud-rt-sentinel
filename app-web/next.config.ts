import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // For Docker deployment
  output: process.env.NODE_ENV === 'production' ? 'standalone' : undefined,
};

export default nextConfig;
