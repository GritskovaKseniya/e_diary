import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'node:path'
import fs from 'node:fs'
import type { Plugin } from 'vite'

const studentsDir = path.resolve(__dirname, '../students')
const staticOutDir = path.join(studentsDir, 'static')
const templatesDir = path.join(studentsDir, 'templates', 'students')

// Vite always writes the built index.html into build.outDir alongside the
// hashed JS/CSS. Django needs it at templates/students/index.html instead,
// so it can be rendered via render(request, 'students/index.html').
function djangoTemplatePlugin(): Plugin {
  return {
    name: 'write-django-template',
    apply: 'build',
    writeBundle(options) {
      const outDir = (options.dir as string) ?? staticOutDir
      const builtHtml = path.join(outDir, 'index.html')
      if (!fs.existsSync(builtHtml)) return
      fs.mkdirSync(templatesDir, { recursive: true })
      fs.copyFileSync(builtHtml, path.join(templatesDir, 'index.html'))
      fs.rmSync(builtHtml)
    },
  }
}

export default defineConfig({
  base: '/students/static/',
  plugins: [react(), djangoTemplatePlugin()],
  build: {
    outDir: staticOutDir,
    emptyOutDir: true,
    assetsDir: 'assets',
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/setupTests.ts'],
    passWithNoTests: true,
  },
})
