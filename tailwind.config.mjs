export default {
  content: ['./src/**/*.{astro,html,js,jsx,md,mdx,svelte,ts,tsx,vue}'],
  safelist: [
    'bg-base-200/30',
    'bg-base-200/50'
  ],
  theme: {
    extend: {
      colors: {
        accent: 'var(--accent)',
        'accent-hover': 'var(--accent-hover)',
        foreground: 'var(--text-white)',
        copy: 'var(--text-gray)',
        muted: 'var(--text-muted)',
        'on-accent': 'var(--accent-on)',
        'surface-dark': 'var(--bg-dark)',
        'base-content': 'var(--text-white)',
        'border-subtle': 'var(--border)',
        'border-icon': 'var(--border-icon)',
        blob: 'color-mix(in srgb, var(--accent) 20%, transparent)'
      },
      fontFamily: {
        'display': ['Bebas Neue', 'sans-serif'],
        'body': ['Poppins', 'sans-serif']
      },
      boxShadow: {
        glow: 'var(--shadow-glow)',
        'glow-sm': '0 0 12px color-mix(in srgb, var(--accent) 25%, transparent)',
        card: 'var(--shadow-card)'
      }
    },
  },
  plugins: [require("@tailwindcss/typography"), require("daisyui")],
  daisyui: {
    themes: ["dark"]
  }
}
