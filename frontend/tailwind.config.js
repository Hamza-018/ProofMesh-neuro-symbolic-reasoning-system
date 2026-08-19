/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      colors: {
        valid:   { DEFAULT: '#16a34a', light: '#dcfce7', border: '#86efac' },
        invalid: { DEFAULT: '#dc2626', light: '#fee2e2', border: '#fca5a5' },
        warning: { DEFAULT: '#d97706', light: '#fef3c7', border: '#fcd34d' },
        neutral: { DEFAULT: '#6b7280', light: '#f3f4f6', border: '#d1d5db' },
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
      },
      keyframes: {
        fadeIn:  { from: { opacity: '0' }, to: { opacity: '1' } },
        slideUp: { from: { opacity: '0', transform: 'translateY(12px)' }, to: { opacity: '1', transform: 'translateY(0)' } },
      },
    },
  },
  plugins: [],
}
