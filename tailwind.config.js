module.exports = {
  content: [
    "./webapp/static/index.html",
    "./webapp/static/khl.html",
    "./webapp/static/js/**/*.js",
    "./webapp/static/khl.js",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          blue: "#0054A6",
          navy: "#0B3B73",
          orange: "#F9A51A",
          slate: "#F5F7FB",
          gold: "#D88A00",
          line: "#D9E1EC",
        },
      },
      boxShadow: {
        panel: "0 20px 60px -34px rgba(0, 46, 95, 0.24)",
        soft: "0 14px 38px -30px rgba(15, 23, 42, 0.2)",
        insetline: "inset 0 1px 0 rgba(255,255,255,0.55)",
      },
    },
  },
};
