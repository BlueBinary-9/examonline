<template>
  <div>
    <h3 style="margin-bottom:20px;">可参加的考试</h3>
    <el-empty v-if="exams.length === 0" description="暂无可参加的考试" />
    <el-row :gutter="20">
      <el-col :span="8" v-for="exam in exams" :key="exam.id">
        <el-card shadow="hover" class="exam-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">{{ exam.title }}</span>
              <el-tag :type="exam.status === 'running' ? 'success' : 'info'" size="small">
                {{ exam.status === 'running' ? '进行中' : '未开始' }}
              </el-tag>
            </div>
          </template>
          <p class="card-desc">{{ exam.description || '暂无说明' }}</p>
          <div class="card-meta">
            <span><el-icon><Clock /></el-icon> {{ exam.duration }} 分钟</span>
            <span><el-icon><List /></el-icon> {{ exam.question_count }} 题</span>
            <span><el-icon><Trophy /></el-icon> {{ exam.total_score }} 分</span>
          </div>
          <div class="card-action">
            <template v-if="exam.my_status === 'submitted'">
              <el-tag type="success" size="large">已交卷 — {{ exam.my_score }} 分</el-tag>
            </template>
            <template v-else-if="exam.status === 'running'">
              <el-button type="primary" size="large" @click="enterExam(exam.id)">进入考试</el-button>
            </template>
            <template v-else>
              <el-tag type="info" size="large">等待教师开始</el-tag>
            </template>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '../../utils/request'
import socket from '../../utils/socket'

const router = useRouter()
const exams = ref([])

async function loadExams() {
  try {
    const res = await request({ url: '/api/student/exams', method: 'get' })
    exams.value = res.data
  } catch (e) { /* */ }
}

function enterExam(id) {
  router.push(`/student/exam/${id}`)
}

onMounted(() => {
  loadExams()
  // 实时监听考试开始通知
  socket.on('exam_started', (data) => {
    loadExams() // 刷新列表
  })
})
</script>

<style scoped>
.exam-card { height: 100%; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: 600; font-size: 16px; }
.card-desc { color: #909399; font-size: 14px; margin-bottom: 12px; min-height: 20px; }
.card-meta { display: flex; gap: 16px; color: #606266; font-size: 13px; margin-bottom: 16px; }
.card-meta span { display: flex; align-items: center; gap: 4px; }
.card-action { text-align: center; }
</style>
