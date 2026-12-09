/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        sand: "#F5F3EE",
        surface: "#FFFFFF",
        ink: "#13231D",
        muted: "#67766F",
        line: "#E3E1D8",
        brand: {
          50: "#EDF6F1",
          100: "#D7EBE0",
          200: "#B0D6C4",
          300: "#7FBBA2",
          400: "#4E9C7F",
          500: "#2F8166",
          600: "#1F6B53",
          700: "#175544",
          800: "#124436",
          900: "#0E352B",
        },
        accent: {
          100: "#F2F7D9",
          200: "#E5F0AF",
          300: "#D5E57F",
          400: "#C4D95A",
          500: "#A9BF3D",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        display: ["Sora", "Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        xl2: "1.25rem",
      },
      boxShadow: {
        card: "0 1px 2px rgba(19,35,29,0.04), 0 8px 24px -12px rgba(19,35,29,0.12)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.35s ease-out both",
      },
    },
  },
  plugins: [],
};
