/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        datacenter: {
          900: '#0B0F19',
          800: '#111827',
          700: '#1F2937',
          600: '#374151',
          500: '#4B5563',
          card: '#131B2E',
          border: '#232F48',
          accent: '#3B82F6',
          glow: '#1E3A8A'
        }
      }
    },
  },
  plugins: [],
}
