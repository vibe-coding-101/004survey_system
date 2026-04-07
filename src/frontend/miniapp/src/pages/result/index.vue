<template>
  <view class="page">
    <view class="result-card">
      <view class="result-icon">🎉</view>
      <view class="result-title">提交成功</view>
      <view class="result-message">{{ message }}</view>
      <button class="result-btn" @tap="goHome">返回首页</button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import Taro, { useRouter } from '@tarojs/taro'

const router = useRouter()
const params = router.params
const message = ref(decodeURIComponent((params.message as string) || '感谢您的参与！'))

function goHome() {
  Taro.switchTab({ url: '/pages/index/index' })
}
</script>

<style lang="scss">
.page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #F1F5F9;
}

.result-card {
  text-align: center;
  padding: 64rpx 48rpx;
  background: #fff;
  border-radius: 24rpx;
  margin: 32rpx;
  box-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.05);
}

.result-icon {
  font-size: 96rpx;
  margin-bottom: 32rpx;
}

.result-title {
  font-size: 36rpx;
  font-weight: 700;
  color: #1E293B;
  margin-bottom: 16rpx;
}

.result-message {
  font-size: 28rpx;
  color: #64748B;
  margin-bottom: 48rpx;
  line-height: 1.6;
}

.result-btn {
  height: 80rpx;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  border-radius: 16rpx;
  font-size: 28rpx;
  line-height: 80rpx;
  border: none;
  padding: 0 64rpx;
}
</style>
