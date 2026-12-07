/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f6fc',
          100: '#dceaf7',
          200: '#bfd9f0',
          300: '#92bfe6',
          400: '#5b9cd8',
          500: '#2d78c4',
          600: '#025298',
          700: '#03437d',
          800: '#073866',
          900: '#0F2942',
          950: '#091a2c',
        },
        navy: {
          800: '#0F2942',
          900: '#0b1e31',
          950: '#06121e',
        },
        dau: {
          blue: '#025298',
          navy: '#0F2942',
          gold: '#C29215',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
