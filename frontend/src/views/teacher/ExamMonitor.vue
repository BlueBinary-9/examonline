<template>
  <div>
    <div class="page-header">
      <h3>监考大屏 — {{ examTitle }}</h3>
      <el-space>
        <el-tag type="success">进行中</el-tag>
        <el-button type="warning" @click="handleEndExam">结束考试</el-button>
        <el-button @click="$router.back()">返回</el-button>
      </el-space>
    </div>

    <el-row :gutter="20" style="margin-bottom:20px;">
      <el-col :span="6">
        <el-card shadow="hover" class="monitor-stat">
          <div class="stat-val">{{ summary.total }}</div><div class="stat-lbl">总人数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="monitor-stat submitted">
          <div class="stat-val">{{ summary.submitted }}</div><div class="stat-lbl">已交卷</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="monitor-stat in-progress">
          <div class="stat-val">{{ summary.in_progress }}</div><div class="stat-lbl">答题中</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="monitor-stat">
          <div class="stat-val">{{ cheatCount }}</div><div class="stat-lbl">切屏警告</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card>
      <template #header><span>学生实时状态</span></template>
      <el-table :data="students" stripe>
        <el-table-column prop="student_username" label="学号" width="120" />
        <el-table-column prop="student_name" label="姓名" width="120" />
        <el-table-column label="状态" width="120">
          <template #default="{row}">
            <el-tag :type="row.status === 'submitted' ? 'success' : 'warning'" size="small">
              {{ row.status === 'submitted' ? '已交卷' : '答题中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="得分" width="80">
          <template #default="{row}">{{ row.status === 'submitted' ? (row.score ?? '-') : '-' }}</template>
        </el-table-column>
        <el-table-column label="切屏次数" width="120">
          <template #default="{row}">
            <span :style="{color: row.cheat_count >= 3 ? '#f56c6c' : '#909399', fontWeight: row.cheat_count >= 3 ? 'bold' : ''}">
              {{ row.cheat_count }}{{ row.cheat_count >= 3 ? ' ⚠' : '' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="交卷时间" min-width="160">
          <template #default="{row}">
            {{ row.submit_time ? new Date(row.submit_time).toLocaleString('zh-CN') : '-' }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../../utils/request'
import socket from '../../utils/socket'

const route = useRoute()
const router = useRouter()
const examId = route.params.id
const examTitle = ref('')
const students = ref([])
const summary = ref({ total: 0, submitted: 0, in_progress: 0 })

const cheatCount = computed(() => students.value.reduce((s, st) => s + st.cheat_count, 0))

async function loadMonitor() {
  try {
    const res = await request({ url: `/api/exams/${examId}/monitor`, method: 'get' })
    examTitle.value = res.data.exam.title
    students.value = res.data.students
    summary.value = res.data.summary
  } catch (e) { /* */ }
}

function setupSocket() {
  socket.emit('teacher_join_monitor', { exam_id: examId })

  socket.on('new_submission', (data) => {
    if (data.exam_id == examId) {
      ElMessage.success(`${data.student_name} 已交卷，得分 ${data.score}`)
      loadMonitor()
    }
  })

  socket.on('student_status_update', (data) => {
    if (data.exam_id == examId) {
      const stu = students.value.find(s => s.student_username === data.student_username)
      if (stu) {
        stu.status = data.status
        if (data.score !== undefined) stu.score = data.score
      }
      loadMonitor()
    }
  })

  socket.on('cheat_alert', (data) => {
    if (data.exam_id == examId) {
      ElMessage.warning(`${data.student_name} 切换窗口！第 ${data.cheat_count} 次`)
      const stu = students.value.find(s => s.student_username === data.student_username)
      if (stu) stu.cheat_count = data.cheat_count
    }
  })
}

async function handleEndExam() {
  try {
    await request({ url: `/api/exams/${examId}/end`, method: 'post' })
    ElMessage.success('考试已结束')
    router.push('/teacher/exams')
  } catch (e) { /* */ }
}

onMounted(() => {
  loadMonitor()
  setupSocket()
})

onBeforeUnmount(() => {
  socket.emit('teacher_leave_monitor', { exam_id: examId })
  socket.off('new_submission')
  socket.off('student_status_update')
  socket.off('cheat_alert')
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.monitor-stat { text-align: center; }
.monitor-stat .stat-val { font-size: 36px; font-weight: 700; color: #303133; }
.monitor-stat .stat-lbl { font-size: 14px; color: #909399; margin-top: 4px; }
.monitor-stat.submitted .stat-val { color: #67c23a; }
.monitor-stat.in-progress .stat-val { color: #e6a23c; }
</style>
