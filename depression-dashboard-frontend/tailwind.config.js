/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // 定義我們剛剛視覺圖的深色背景
        'dashboard-bg': '#1e1e1e',
        'dashboard-card': '#2d2d2d',
      }
    },
  },
  plugins: [],
}