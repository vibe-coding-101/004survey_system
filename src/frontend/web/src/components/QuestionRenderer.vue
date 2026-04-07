<template>
  <div class="question-renderer">
    <!-- 题干 -->
    <div class="mb-3">
      <label class="text-base font-medium text-gray-900">
        <span class="text-primary-600 mr-1">{{ question.sort_order }}.</span>
        {{ question.title }}
        <span v-if="question.required" class="text-error-600 ml-1">*</span>
      </label>
    </div>

    <!-- 单选题 -->
    <div v-if="question.question_type === 'radio'" class="space-y-2">
      <label
        v-for="option in question.options"
        :key="option.id"
        :class="[
          'flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-all duration-150',
          modelValue === option.id
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50',
        ]"
      >
        <input
          type="radio"
          :name="`q_${question.id}`"
          :value="option.id"
          :checked="modelValue === option.id"
          class="w-4 h-4 text-primary-600 border-gray-300 focus:ring-primary-500"
          @change="handleChange(option.id)"
        />
        <span class="text-sm text-gray-700">{{ option.content }}</span>
      </label>
    </div>

    <!-- 多选题 -->
    <div v-if="question.question_type === 'checkbox'" class="space-y-2">
      <label
        v-for="option in question.options"
        :key="option.id"
        :class="[
          'flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-all duration-150',
          (modelValue as string[] || []).includes(option.id)
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50',
        ]"
      >
        <input
          type="checkbox"
          :value="option.id"
          :checked="(modelValue as string[] || []).includes(option.id)"
          class="w-4 h-4 rounded text-primary-600 border-gray-300 focus:ring-primary-500"
          @change="handleCheckboxChange(option.id)"
        />
        <span class="text-sm text-gray-700">{{ option.content }}</span>
      </label>
    </div>

    <!-- 填空题 -->
    <div v-if="question.question_type === 'text'">
      <textarea
        :value="modelValue as string"
        placeholder="请输入您的答案"
        rows="3"
        class="w-full border border-gray-200 rounded-lg p-3 text-sm text-gray-700 placeholder-gray-400 focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all resize-none"
        @input="handleInput(($event.target as HTMLTextAreaElement).value)"
      />
    </div>

    <!-- 评分题 -->
    <div v-if="question.question_type === 'rating'" class="flex items-center gap-2">
      <button
        v-for="n in 5"
        :key="n"
        class="text-2xl transition-all duration-150 hover:scale-110 focus:outline-none"
        :class="(modelValue as number) >= n ? 'text-yellow-400' : 'text-gray-300 hover:text-yellow-300'"
        @click="handleChange(n)"
      >
        ★
      </button>
      <span v-if="modelValue" class="text-sm text-gray-500 ml-2">
        {{ modelValue }} 分
      </span>
    </div>

    <!-- 下拉选择 -->
    <div v-if="question.question_type === 'select'">
      <select
        :value="modelValue as string"
        class="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm text-gray-700 bg-white focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
        @change="handleChange(($event.target as HTMLSelectElement).value)"
      >
        <option value="" disabled>请选择</option>
        <option
          v-for="option in question.options"
          :key="option.id"
          :value="option.id"
        >
          {{ option.content }}
        </option>
      </select>
    </div>

    <!-- 必填校验提示 -->
    <p v-if="showError" class="text-xs text-error-600 mt-2">
      请完成此题后再继续
    </p>
  </div>
</template>

<script setup lang="ts">
import type { Question } from '@/api/survey'

const props = defineProps<{
  question: Question
  modelValue: string | string[] | number | null
  showError?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string | string[] | number]
}>()

// 单选 / 评分 / 下拉选择变更
function handleChange(value: string | number) {
  emit('update:modelValue', value)
}

// 多选变更
function handleCheckboxChange(optionId: string) {
  const current = (props.modelValue as string[]) || []
  const newValue = current.includes(optionId)
    ? current.filter(id => id !== optionId)
    : [...current, optionId]
  emit('update:modelValue', newValue)
}

// 文本输入
function handleInput(value: string) {
  emit('update:modelValue', value)
}
</script>
