import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return undefined
          if (id.includes('/recharts/')) return 'recharts'
          const match = id.match(/node_modules\/((?:@[^/]+\/)?[^/]+)/)
          const name = match?.[1]
          if (!name) return undefined
          if (name.startsWith('d3-') || name === 'victory-vendor' || name === 'internmap' || name === 'delaunator' || name === 'robust-predicates') {
            return `vendor-${name.replace('/', '-')}`
          }
          return undefined
        },
      },
    },
  },
})
