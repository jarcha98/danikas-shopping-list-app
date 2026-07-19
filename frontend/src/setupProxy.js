const { createProxyMiddleware } = require("http-proxy-middleware");

// Same-origin /api → backend so auth cookies work in dev (port 3000 only).
module.exports = function (app) {
  const target = process.env.PROXY_TARGET || "http://127.0.0.1:8000";

  app.use(
    "/api",
    createProxyMiddleware({
      target,
      changeOrigin: true,
    })
  );
};
