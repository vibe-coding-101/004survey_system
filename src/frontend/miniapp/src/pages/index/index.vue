<template>
  <view class="page">
    <!-- 顶部搜索 -->
    <view class="search-bar">
      <input
        class="search-input"
        v-model="shareCode"
        placeholder="输入问卷码开始填写"
        confirm-type="search"
        @confirm="handleSearch"
      />
      <button class="search-btn" @tap="handleSearch">查找</button>
    </view>

    <!-- 最近填写 -->
    <view class="section" v-if="recentSurveys.length > 0">
      <view class="section-title">最近填写</view>
      <view
        v-for="item in recentSurveys"
        :key="item.shareCode"
        class="survey-card"
        @tap="goToFill(item.shareCode)"
      >
        <view class="survey-title">{{ item.title }}</view>
        <view class="survey-meta">{{ item.date }}</view>
      </view>
    </view>

    <!-- 空态引导 -->
    <view class="empty-state" v-if="recentSurveys.length === 0">
      <view class="empty-icon">📋</view>
      <view class="empty-text">输入问卷码开始填写问卷</view>
      <view class="empty-hint">扫描二维码或手动输入问卷码</view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import Taro from '@tarojs/taro'

const shareCode = ref('')
const recentSurveys = ref<Array<{ shareCode: string; title: string; date: string }>>([])

// 从本地存储加载最近填写记录
function loadRecent() {
  const stored = Taro.getStorageSync('recent_surveys')
  if (stored) {
    try {
      recentSurveys.value = JSON.parse(stored)
    } catch {
      recentSurveys.value = []
    }
  }
}

// 搜索问卷
async function handleSearch() {
  const code = shareCode.value.trim()
  if (!code) {
    Taro.showToast({ title: '请输入问卷码', icon: 'none' })
    return
  }
  goToFill(code)
}

// 跳转填写页
function goToFill(code: string) {
  Taro.navigateTo({
    url: `/pages/fill/index?shareCode=${code}`,
  })
}

loadRecent()
</script>

<style lang="scss">
.page {
  min-height: 100vh;
  padding: 32rpx;
  background-color: #F1F5F9;
}

.search-bar {
  display: flex;
  gap: 16rpx;
  margin-bottom: 48rpx;
}

.search-input {
  flex: 1;
  height: 80rpx;
  padding: 0 24rpx;
  background: #fff;
  border: 2rpx solid #CBD5E1;
  border-radius: 16rpx;
  font-size: 28rpx;
}

.search-btn {
  height: 80rpx;
  padding: 0 32rpx;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  border-radius: 16rpx;
  font-size: 28rpx;
  line-height: 80rpx;
  border: none;
}

.section {
  margin-bottom: 32rpx;
}

.section-title {
  font-size: 28rpx;
  font-weight: 600;
  color: #1E293B;
  margin-bottom: 16rpx;
}

.survey-card {
  background: #fff;
  border-radius: 16rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
  box-shadow: 0 2rpx 4rpx rgba(0, 0, 0, 0.05);
}

.survey-title {
  font-size: 30rpx;
  font-weight: 500;
  color: #1E293B;
  margin-bottom: 8rpx;
}

.survey-meta {
  font-size: 24rpx;
  color: #64748B;
}

.empty-state {
  text-align: center;
  padding: 120rpx 0;
}

.empty-icon {
  font-size: 80rpx;
  margin-bottom: 24rpx;
}

.empty-text {
  font-size: 32rpx;
  font-weight: 500;
  color: #334155;
  margin-bottom: 12rpx;
}

.empty-hint {
  font-size: 26rpx;
  color: #94A3B8;
}
</style>
