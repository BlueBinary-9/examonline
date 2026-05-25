<template>
  <div>
    <div class="page-header">
      <h3>成绩统计 — {{ examTitle }}</h3>
      <el-space>
        <el-tag>满分：{{ totalScore }} 分</el-tag>
        <el-tag type="success">已交卷：{{ results.length }} 人</el-tag>
        <el-button type="primary" @click="handleExport">导出 Excel</el-button>
        <el-button @click="$router.back()">返回</el-button>
      </el-space>
    </div>

    <el-card>
      <el-table :data="results" stripe>
        <el-table-column type="index" label="排名" width="60" />
        <el-table-column prop="student_username" label="学号" width="120" />
        <el-table-column prop="student_name" label="姓名" width="120" />
        <el-table-column prop="score" label="得分" width="100" sortable />
        <el-table-column label="得分率" width="100">
          <template #default="{row}">
            {{ totalScore > 0 ? (row.score / totalScore * 100).toFixed(1) + '%' : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="cheat_count" label="切屏次数" width="100" />
        <el-table-column prop="used_time" label="用时(分钟)" width="100" />
        <el-table-column label="交卷时间" min-width="160">
          <template #default="{row}">
            {{ row.submit_time ? new Date(row.submit_time).toLocaleString('zh-CN') : '-' }}
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:20px;">
        <p style="color:#909399;">
          平均分：{{ avgScore.toFixed(1) }} |
          最高分：{{ maxScore }} |
          最低分：{{ minScore }} |
          及格率(60%)：{{ passRate.toFixed(1) }}%
        </p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../../utils/request'

const route = useRoute()
const examId = route.params.id
const examTitle = ref('')
const totalScore = ref(0)
const results = ref([])

const avgScore = computed(() => {
  if (results.value.length === 0) return 0
  return results.value.reduce((s, r) => s + (r.score || 0), 0) / results.value.length
})
const maxScore = computed(() => results.value.length ? Math.max(...results.value.map(r => r.score || 0)) : 0)
const minScore = computed(() => results.value.length ? Math.min(...results.value.map(r => r.score || 0)) : 0)
const passRate = computed(() => {
  if (results.value.length === 0 || totalScore.value === 0) return 0
  const passLine = totalScore.value * 0.6
  return results.value.filter(r => (r.score || 0) >= passLine).length / results.value.length * 100
})

async function loadResults() {
  try {
    const res = await request({ url: `/api/exams/${examId}/results`, method: 'get' })
    examTitle.value = res.data.exam_title
    totalScore.value = res.data.total_score
    results.value = res.data.list
  } catch (e) { /* */ }
}

function handleExport() {
  const token = localStorage.getItem('token')
  const a = document.createElement('a')
  a.href = `/api/exams/${examId}/results/export`
  a.download = ''
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  ElMessage.success('导出成功')
}

onMounted(loadResults)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 8px; }
</style>
