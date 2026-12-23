/** @type {import('tailwindcss').Config} */
// Colours come from CSS variables in src/styles/tokens.css (single source of truth).
const v = (name) => `var(--${name})`;

export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        peach: { 50: v("peach-50"), 100: v("peach-100"), 200: v("peach-200"), 500: v("peach-500"), 600: v("peach-600") },
        cream: { 50: v("cream-50"), 100: v("cream-100"), 200: v("cream-200") },
        gold: { 300: v("gold-300"), 400: v("gold-400"), text: v("gold-text") },
        caramel: v("caramel"),
        control: v("control"),
        ink: { DEFAULT: v("ink"), soft: v("ink-soft") },
        danger: v("danger"),
        success: v("success"),
      },
      fontFamily: {
        display: v("font-display"),
        body: v("font-body"),
      },
      borderRadius: { sm: v("radius-sm"), md: v("radius-md"), lg: v("radius-lg") },
      boxShadow: { soft: v("shadow-soft"), lift: v("shadow-lift") },
    },
  },
  plugins: [],
};
