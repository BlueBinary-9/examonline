<template>
  <div>
    <div class="page-header">
      <h3>考试管理</h3>
      <el-button type="primary" @click="$router.push('/teacher/exam/create')">
        <el-icon><Plus /></el-icon> 创建考试
      </el-button>
    </div>

    <el-card>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="title" label="考试名称" min-width="200" />
        <el-table-column prop="question_count" label="题目数" width="80" />
        <el-table-column prop="total_score" label="总分" width="80" />
        <el-table-column prop="duration" label="时长(分钟)" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{row}">
            <el-tag :type="statusType(row.status)">{{ statusMap[row.status] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="340">
          <template #default="{row}">
            <el-button v-if="row.status === 'pending'" type="success" text size="small" @click="handleStart(row.id)">
              开始考试
            </el-button>
            <el-button v-if="row.status === 'running'" type="warning" text size="small" @click="handleEnd(row.id)">
              结束考试
            </el-button>
            <el-button v-if="row.status !== 'running'" type="primary" text size="small" @click="$router.push(`/teacher/exam/${row.id}/edit`)">
              编辑
            </el-button>
            <el-button v-if="row.status === 'running'" type="primary" text size="small" @click="$router.push(`/teacher/exam/${row.id}/monitor`)">
              监考
            </el-button>
            <el-button v-if="row.status === 'ended'" type="info" text size="small" @click="$router.push(`/teacher/exam/${row.id}/results`)">
              成绩
            </el-button>
            <el-popconfirm v-if="row.status !== 'running'" title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button type="danger" text size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:16px;text-align:right;">
        <el-pagination
          background layout="total, prev, pager, next"
          :total="total" :page-size="pageSize" v-model:current-page="page"
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import request from '../../utils/request'

const statusMap = { pending: '未开始', running: '进行中', ended: '已结束' }
const statusType = (s) => ({ pending: 'info', running: 'success', ended: '' }[s])

const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)

async function fetchData() {
  loading.value = true
  try {
    const res = await request({
      url: '/api/exams', method: 'get',
      params: { page: page.value, pageSize: pageSize.value }
    })
    list.value = res.data.list
    total.value = res.data.total
  } catch (e) { /* */ }
  finally { loading.value = false }
}

async function handleStart(id) {
  await request({ url: `/api/exams/${id}/start`, method: 'post' })
  ElMessage.success('考试已开始')
  fetchData()
}

async function handleEnd(id) {
  await request({ url: `/api/exams/${id}/end`, method: 'post' })
  ElMessage.success('考试已结束')
  fetchData()
}

async function handleDelete(id) {
  await request({ url: `/api/exams/${id}`, method: 'delete' })
  ElMessage.success('删除成功')
  fetchData()
}

onMounted(fetchData)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
</style>
