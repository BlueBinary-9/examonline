<template>
  <div>
    <h3 style="margin-bottom:20px;">我的成绩</h3>

    <el-empty v-if="results.length === 0" description="暂无成绩记录" />

    <el-card v-else>
      <el-table :data="results" stripe @row-click="showDetail" style="cursor:pointer;">
        <el-table-column prop="exam_title" label="考试名称" min-width="200" />
        <el-table-column label="得分" width="120">
          <template #default="{row}">
            <span :style="{color: row.score >= row.total_score * 0.6 ? '#67c23a' : '#f56c6c', fontWeight:'bold'}">
              {{ row.score }} / {{ row.total_score }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="正确率" width="100">
          <template #default="{row}">
            {{ row.total_score > 0 ? (row.score / row.total_score * 100).toFixed(1) + '%' : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="cheat_count" label="切屏次数" width="100" />
        <el-table-column label="交卷时间" min-width="160">
          <template #default="{row}">
            {{ row.submit_time ? new Date(row.submit_time).toLocaleString('zh-CN') : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{row}">
            <el-button type="primary" text size="small" @click.stop="showDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 成绩详情弹窗 -->
    <el-dialog title="成绩详情" v-model="dialogVisible" width="800px" destroy-on-close>
      <template v-if="detail">
        <p style="margin-bottom:12px;">
          <strong>{{ detail.exam_title }}</strong> &nbsp;
          得分：<strong :style="{color: detail.my_score >= detail.total_score * 0.6 ? '#67c23a' : '#f56c6c'}">
            {{ detail.my_score }} / {{ detail.total_score }}
          </strong>
        </p>
        <div v-for="(item, idx) in detail.answers" :key="idx" class="answer-review">
          <div class="ar-header">
            <span class="ar-num">第 {{ idx + 1 }} 题</span>
            <el-tag size="small" :type="item.is_correct ? 'success' : 'danger'">
              {{ item.is_correct ? '正确' : '错误' }} ({{ item.score }}分)
            </el-tag>
          </div>
          <p class="ar-content">{{ item.question?.content }}</p>
          <div class="ar-answer">
            <p v-if="item.question?.type !== 'fill' && item.question?.options">
              选项：{{ item.question.options.join('、') }}
            </p>
            <p>你的答案：<span :class="item.is_correct ? 'correct' : 'wrong'">
              {{ item.student_answer?.join('、') || '(未作答)' }}
            </span></p>
            <p>正确答案：<span class="correct">{{ item.question?.answer?.join('、') }}</span></p>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '../../utils/request'

const results = ref([])
const dialogVisible = ref(false)
const detail = ref(null)

async function loadResults() {
  try {
    const res = await request({ url: '/api/student/results', method: 'get' })
    results.value = res.data
  } catch (e) {
    console.error('加载成绩列表失败:', e)
  }
}

async function showDetail(row) {
  try {
    const res = await request({ url: `/api/student/results/${row.record_id}`, method: 'get' })
    detail.value = res.data
    dialogVisible.value = true
  } catch (e) {
    console.error('加载成绩详情失败:', e)
  }
}

onMounted(loadResults)
</script>

<style scoped>
.answer-review {
  padding: 12px 0; border-bottom: 1px solid #ebeef5;
}
.ar-header { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
.ar-num { font-weight: 600; }
.ar-content { font-size: 15px; line-height: 1.6; margin-bottom: 8px; }
.ar-answer { font-size: 14px; color: #606266; line-height: 1.8; }
.correct { color: #67c23a; font-weight: 500; }
.wrong { color: #f56c6c; font-weight: 500; }
</style>
