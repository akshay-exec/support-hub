import type { NextConfig } from "next";

const djangoOrigin = (
  process.env.DJANGO_API_ORIGIN || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const nextConfig: NextConfig = {
  skipTrailingSlashRedirect: true,
  allowedDevOrigins: ["localhost", "127.0.0.1", "192.168.1.2"],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${djangoOrigin}/api/:path*/`,
      },
      {
        source: "/tickets/attachments/:path*",
        destination: `${djangoOrigin}/tickets/attachments/:path*/`,
      },
      {
        source: "/media/:path*",
        destination: `${djangoOrigin}/media/:path*`,
      },
      {
        source: "/dashboard/admin/tickets/export.csv",
        destination: `${djangoOrigin}/dashboard/admin/tickets/export.csv`,
      },
    ];
  },
};

export default nextConfig;
