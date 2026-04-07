/**
 * 前端测试配置
 *
 * Vitest 全局配置，提供 Vue 组件测试所需的插件和 mock。
 */

import { config } from '@vue/test-utils'
import { vi } from 'vitest'
import { createRouter, createMemoryHistory } from 'vue-router'

// mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {}
  return {
    getItem: vi.fn((key: string) => store[key] || null),
    setItem: vi.fn((key: string, value: string) => {
      store[key] = value
    }),
    removeItem: vi.fn((key: string) => {
      delete store[key]
    }),
    clear: vi.fn(() => {
      store = {}
    }),
    get length() {
      return Object.keys(store).length
    },
    key: vi.fn((index: number) => Object.keys(store)[index] || null),
  }
})()

Object.defineProperty(global, 'localStorage', { value: localStorageMock })

// mock matchMedia（Vue 组件可能使用）
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// mock IntersectionObserver
class IntersectionObserverMock {
  observe = vi.fn()
  unobserve = vi.fn()
  disconnect = vi.fn()
}
Object.defineProperty(global, 'IntersectionObserver', {
  value: IntersectionObserverMock,
})

// Vue Test Utils 全局配置
config.global.stubs = {
  RouterLink: true,
  RouterView: true,
}
