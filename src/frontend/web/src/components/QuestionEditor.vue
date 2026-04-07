<template>
  <div
    :class="[
      'bg-white rounded-lg border-2 p-5 transition-all duration-150',
      selected ? 'border-primary-500 shadow-md' : 'border-gray-200 hover:border-gray-300',
    ]"
    @click="$emit('select')"
  >
    <!-- 题目头部 -->
    <div class="flex items-start gap-3 mb-3">
      <!-- 拖拽手柄 -->
      <div class="drag-handle cursor-grab active:cursor-grabbing text-gray-300 hover:text-gray-500 pt-1">
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 8h16M4 16h16" />
        </svg>
      </div>

      <!-- 题号 -->
      <span class="text-sm font-semibold text-primary-600 pt-0.5 flex-shrink-0">
        {{ index + 1 }}.
      </span>

      <!-- 题干编辑 -->
      <input
        v-model="localQuestion.title"
        type="text"
        placeholder="请输入题目"
        class="flex-1 text-base font-medium text-gray-900 placeholder-gray-300 border-0 border-b border-transparent focus:border-primary-500 focus:ring-0 outline-none pb-1 transition-colors"
        @input="handleUpdate"
      />

      <!-- 操作按钮 -->
      <div class="flex items-center gap-1 flex-shrink-0">
        <button
          class="p-1.5 text-gray-400 hover:text-error-600 rounded transition-colors"
          title="删除题目"
          @click.stop="$emit('delete')"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      </div>
    </div>

    <!-- 选项编辑区域（radio / checkbox / select） -->
    <div
      v-if="['radio', 'checkbox', 'select'].includes(localQuestion.question_type)"
      class="ml-8 space-y-2"
    >
      <div
        v-for="(option, oi) in localQuestion.options"
        :key="option.id"
        class="flex items-center gap-2 group"
      >
        <!-- 题型图标 -->
        <div class="flex-shrink-0">
          <div v-if="localQuestion.question_type === 'radio'" class="w-4 h-4 rounded-full border border-gray-300" />
          <div v-else-if="localQuestion.question_type === 'checkbox'" class="w-4 h-4 rounded border border-gray-300" />
          <div v-else class="w-4 h-4 rounded border border-gray-300 flex items-center justify-center text-[10px] text-gray-400">
            <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
          </div>
        </div>

        <!-- 选项内容编辑 -->
        <input
          :value="option.content"
          type="text"
          placeholder="选项内容"
          class="flex-1 text-sm text-gray-700 placeholder-gray-300 border-0 border-b border-transparent focus:border-primary-500 focus:ring-0 outline-none py-1 transition-colors"
          @input="updateOption(oi, ($event.target as HTMLInputElement).value)"
        />

        <!-- 删除选项 -->
        <button
          v-if="localQuestion.options.length > 1"
          class="p-1 text-gray-300 hover:text-error-600 opacity-0 group-hover:opacity-100 transition-all"
          @click="removeOption(oi)"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <!-- 添加选项 -->
      <button
        class="flex items-center gap-2 text-sm text-primary-600 hover:text-primary-500 ml-6 mt-1 transition-colors"
        @click="addOption"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
        </svg>
        添加选项
      </button>
    </div>

    <!-- 填空题占位 -->
    <div v-if="localQuestion.question_type === 'text'" class="ml-8">
      <div class="border-b border-dashed border-gray-200 py-2 text-sm text-gray-400">
        填空题 - 填写者将在此处输入文本
      </div>
    </div>

    <!-- 评分题配置 -->
    <div v-if="localQuestion.question_type === 'rating'" class="ml-8 flex items-center gap-1">
      <span
        v-for="n in 5"
        :key="n"
        class="text-xl text-gray-300"
      >
        ★
      </span>
      <span class="text-sm text-gray-400 ml-2">1-5 星评分</span>
    </div>

    <!-- 底部属性栏 -->
    <div class="flex items-center gap-4 mt-3 ml-8 text-xs text-gray-500">
      <span class="px-2 py-0.5 rounded bg-gray-100 text-gray-500">
        {{ questionTypeLabel }}
      </span>
      <label class="flex items-center gap-1 cursor-pointer select-none">
        <input
          type="checkbox"
          :checked="localQuestion.required"
          class="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
          @change="toggleRequired"
        />
        必填
      </label>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import type { Question } from '@/api/survey'

const props = defineProps<{
  question: Question
  index: number
  selected: boolean
}>()

const emit = defineEmits<{
  select: []
  delete: []
  update: [question: Question]
}>()

// 本地编辑副本
const localQuestion = ref<Question>({ ...props.question, options: [...props.question.options] })

// 同步外部变更
watch(() => props.question, (newVal) => {
  localQuestion.value = { ...newVal, options: [...newVal.options] }
}, { deep: true })

// 题型中文标签
const questionTypeLabel = {
  radio: '单选题',
  checkbox: '多选题',
  text: '填空题',
  rating: '评分题',
  select: '下拉选择',
}[props.question.question_type] || '未知题型'

// 添加选项
function addOption() {
  const newId = `opt_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`
  localQuestion.value.options.push({ id: newId, content: '' })
  handleUpdate()
}

// 删除选项
function removeOption(index: number) {
  localQuestion.value.options.splice(index, 1)
  handleUpdate()
}

// 更新选项内容
function updateOption(index: number, content: string) {
  localQuestion.value.options[index].content = content
  handleUpdate()
}

// 切换必填
function toggleRequired() {
  localQuestion.value.required = !localQuestion.value.required
  handleUpdate()
}

// 触发更新
function handleUpdate() {
  emit('update', { ...localQuestion.value, options: [...localQuestion.value.options] })
}
</script>
