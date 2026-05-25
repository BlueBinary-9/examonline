<template>
  <div>
    <h3 style="margin-bottom:20px;">教师工作台</h3>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card" @click="$router.push('/teacher/questions')">
          <div class="stat-icon" style="background:#e6f7ff"><el-icon size="32" color="#1890ff"><Collection /></el-icon></div>
          <div class="stat-info">
            <div class="stat-num">{{ stats.question_count }}</div>
            <div class="stat-label">题库数量</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card" @click="$router.push('/teacher/exams')">
          <div class="stat-icon" style="background:#f6ffed"><el-icon size="32" color="#52c41a"><Document /></el-icon></div>
          <div class="stat-info">
            <div class="stat-num">{{ stats.exam_count }}</div>
            <div class="stat-label">考试总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card" @click="$router.push('/teacher/exams')">
          <div class="stat-icon" style="background:#fff7e6"><el-icon size="32" color="#fa8c16"><Clock /></el-icon></div>
          <div class="stat-info">
            <div class="stat-num">{{ stats.running_count }}</div>
            <div class="stat-label">进行中</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top:20px;">
      <template #header><span>快捷操作</span></template>
      <el-space>
        <el-button type="primary" @click="$router.push('/teacher/questions')">
          <el-icon><Collection /></el-icon> 管理题库
        </el-button>
        <el-button type="success" @click="$router.push('/teacher/exam/create')">
          <el-icon><Plus /></el-icon> 创建考试
        </el-button>
        <el-button @click="$router.push('/teacher/exams')">
          <el-icon><List /></el-icon> 查看考试
        </el-button>
      </el-space>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '../../utils/request'

const stats = ref({ question_count: 0, exam_count: 0, running_count: 0 })

onMounted(async () => {
  try {
    const res = await request({ url: '/api/teacher/stats', method: 'get' })
    stats.value = res.data
  } catch (e) { /* */ }
})
</script>

<style scoped>
.stat-card { cursor: pointer; }
.stat-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; }
.stat-icon { width: 64px; height: 64px; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
.stat-num { font-size: 28px; font-weight: 700; color: #303133; }
.stat-label { font-size: 14px; color: #909399; margin-top: 2px; }
</style>
