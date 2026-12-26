/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts}'],
  theme: {
    extend: {
      colors: {
        // v2.8 雾海编辑风：暖纸 + 墨色 + 青苔墨绿；与 src/assets/styles/main.css 保持同步
        mist: {
          50: '#F8F5EE',
          100: '#F6F2EA',
          200: '#EFE9DE',
          300: '#E5DED0',
        },
        ink: {
          900: '#24281F',
          700: '#4B4D3D',
          500: '#67624F',
          400: '#82796A',
          300: '#C5BCA8',
        },
        // 五音色（古琴音疗）
        gong: '#E8B8A8',   // 宫 - 土 - 脾
        shang: '#E8C5A8',  // 商 - 金 - 肺
        jue: '#A8C5A0',    // 角 - 木 - 肝
        zhi: '#E8A8B8',    // 徵 - 火 - 心
        yu: '#A8B8C5',     // 羽 - 水 - 肾
        // 强调色
        accent: '#3E5C4B',
        accentDark: '#2C4537',
      },
      fontFamily: {
        serif: ['"Songti SC"', '"STSong"', '"Noto Serif SC"', '"Source Han Serif SC"', '"SimSun"', 'serif'],
        sans: ['"PingFang SC"', '"Hiragino Sans GB"', '"Microsoft YaHei"', '"Source Han Sans SC"', '-apple-system', 'sans-serif'],
      },
      borderRadius: {
        '4xl': '32px',
      },
      animation: {
        'breathe': 'breathe 6s ease-in-out infinite',
        'float': 'float 4s ease-in-out infinite',
        'fade-up': 'fadeUp 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards',
      },
      keyframes: {
        breathe: {
          '0%, 100%': { transform: 'scale(1)', opacity: '1' },
          '50%': { transform: 'scale(1.04)', opacity: '0.9' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-12px)' },
        },
        fadeUp: {
          from: { opacity: '0', transform: 'translateY(24px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
