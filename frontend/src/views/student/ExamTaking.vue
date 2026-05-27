<template>
  <div class="exam-taking">
    <!-- 顶部信息栏 -->
    <div class="exam-topbar">
      <div class="exam-info">
        <h3>{{ examData.title }}</h3>
        <span>共 {{ questions.length }} 题 | 满分 {{ examData.total_score }} 分</span>
      </div>
      <div class="countdown-box">
        <span class="countdown-label">剩余时间</span>
        <span class="countdown-time" :class="{ 'time-danger': remainingSeconds < 300 }">
          {{ formatTime(remainingSeconds) }}
        </span>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- 左侧答题区 -->
      <el-col :span="18">
        <el-card v-for="(q, idx) in questions" :key="q.id" class="question-card" :class="{ 'question-active': currentIdx === idx }" :id="`q-${idx}`">
          <template #header>
            <div class="q-header">
              <span class="q-num">第 {{ idx + 1 }} 题</span>
              <el-tag size="small" :type="qTagType(q.type)">{{ typeMap[q.type] }}</el-tag>
              <span class="q-score">{{ q.score }} 分</span>
            </div>
          </template>
          <div class="q-content">{{ q.content }}</div>

          <!-- 单选/判断 -->
          <el-radio-group v-if="q.type === 'single' || q.type === 'judge'" v-model="answers[q.id]" class="q-options" @change="saveAnswer(q.id)">
            <el-radio v-for="(opt, oIdx) in q.options" :key="oIdx" :value="opt" class="q-option-item">
              {{ labels[oIdx] }}. {{ opt }}
            </el-radio>
          </el-radio-group>

          <!-- 多选 -->
          <el-checkbox-group v-else-if="q.type === 'multiple'" v-model="answers[q.id]" class="q-options" @change="saveAnswer(q.id)">
            <el-checkbox v-for="(opt, oIdx) in q.options" :key="oIdx" :value="opt" class="q-option-item">
              {{ labels[oIdx] }}. {{ opt }}
            </el-checkbox>
          </el-checkbox-group>

          <!-- 填空 -->
          <div v-else-if="q.type === 'fill'" class="q-options">
            <el-input v-model="answers[q.id][0]" placeholder="请输入答案" @change="saveAnswer(q.id)" style="max-width:400px;" />
          </div>
        </el-card>

        <div class="submit-area">
          <el-button type="primary" size="large" @click="handleSubmit" :loading="submitting">
            <el-icon><Finished /></el-icon> 交 卷
          </el-button>
          <span class="submit-hint">交卷后将无法修改，请确认所有题目已作答</span>
        </div>
      </el-col>

      <!-- 右侧答题卡 -->
      <el-col :span="6">
        <el-card class="answer-sheet">
          <template #header><span>答题卡</span></template>
          <div class="sheet-grid">
            <div
              v-for="(q, idx) in questions"
              :key="q.id"
              class="sheet-item"
              :class="{
                'sheet-done': answers[q.id] && answers[q.id].length > 0 && (answers[q.id][0] !== ''),
                'sheet-current': currentIdx === idx
              }"
              @click="scrollToQuestion(idx)"
            >
              {{ idx + 1 }}
            </div>
          </div>
          <el-divider />
          <div class="sheet-legend">
            <span><span class="dot done"></span> 已答</span>
            <span><span class="dot current"></span> 当前</span>
            <span><span class="dot"></span> 未答</span>
          </div>
          <div style="margin-top:12px;color:#909399;font-size:13px;">
            已答：{{ answeredCount }} / {{ questions.length }}
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../../utils/request'
import socket from '../../utils/socket'

const route = useRoute()
const router = useRouter()
const examId = route.params.id

const typeMap = { single: '单选', multiple: '多选', judge: '判断', fill: '填空' }
const labels = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
const qTagType = (t) => ({ single: '', multiple: 'success', judge: 'warning', fill: 'info' }[t])

const examData = ref({ title: '', total_score: 0, duration: 0, end_time: null })
const questions = ref([])
const recordId = ref(null)
const answers = reactive({})
const submitting = ref(false)
const currentIdx = ref(0)
const remainingSeconds = ref(0)
const cheatCount = ref(0)
let timerInterval = null
let cheating = false

const answeredCount = computed(() => {
  return questions.value.filter(q => {
    const a = answers[q.id]
    return a && a.length > 0 && a.some(v => v !== '' && v !== undefined)
  }).length
})

function formatTime(secs) {
  const m = Math.floor(secs / 60)
  const s = secs % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function scrollToQuestion(idx) {
  currentIdx.value = idx
  const el = document.getElementById(`q-${idx}`)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function saveAnswer(questionId) {
  try {
    await request({
      url: `/api/student/exams/${examId}/save`, method: 'post',
      data: { question_id: questionId, answer: answers[questionId] || [] }
    })
  } catch (e) { /* ignore save errors */ }
}

async function enterExam() {
  try {
    const res = await request({ url: `/api/student/exams/${examId}/enter`, method: 'get' })
    examData.value = res.data.exam
    questions.value = res.data.questions || []
    recordId.value = res.data.record_id

    // 初始化答案
    questions.value.forEach(q => {
      if (q.student_answer && q.student_answer.length > 0) {
        answers[q.id] = [...q.student_answer]
      } else if (q.type === 'multiple') {
        answers[q.id] = []
      } else if (q.type === 'fill') {
        answers[q.id] = ['']
      } else {
        answers[q.id] = []
      }
    })

    // 计算剩余时间
    if (examData.value.end_time) {
      let endStr = examData.value.end_time
      if (!endStr.endsWith('Z') && !endStr.includes('+') && !endStr.includes('-', 10)) {
        endStr += 'Z'
      }
      remainingSeconds.value = Math.max(0, Math.floor((new Date(endStr) - new Date()) / 1000))
    }
    startTimer()
  } catch (e) {
    router.push('/student/dashboard')
  }
}

function startTimer() {
  timerInterval = setInterval(() => {
    if (remainingSeconds.value > 0) {
      remainingSeconds.value--
    } else {
      clearInterval(timerInterval)
      autoSubmit()
    }
  }, 1000)
}

function autoSubmit() {
  ElMessageBox.alert('考试时间已到，系统将自动交卷', '提示', {
    confirmButtonText: '确定',
    callback: () => doSubmit()
  })
}

async function handleSubmit() {
  const unanswered = questions.value.filter(q => {
    const a = answers[q.id]
    return !a || a.length === 0 || (a.length === 1 && a[0] === '')
  })
  if (unanswered.length > 0) {
    try {
      await ElMessageBox.confirm(`还有 ${unanswered.length} 道题未作答，确定要交卷吗？`, '确认交卷', {
        confirmButtonText: '确定交卷', cancelButtonText: '继续检查', type: 'warning'
      })
    } catch { return }
  }
  doSubmit()
}

async function doSubmit() {
  submitting.value = true
  try {
    const res = await request({ url: `/api/student/exams/${examId}/submit`, method: 'post' })
    clearInterval(timerInterval)
    ElMessage.success(`交卷成功！得分：${res.data.score} 分`)
    router.push('/student/dashboard')
  } catch (e) { /* */ }
  finally { submitting.value = false }
}

function setupSocket() {
  socket.emit('join_exam', { exam_id: examId })

  socket.on('exam_ended', (data) => {
    if (data.exam_id == examId) {
      clearInterval(timerInterval)
      ElMessage.warning('教师已结束考试')
      ElMessageBox.alert('教师已提前结束考试，系统将自动交卷', '考试结束', {
        confirmButtonText: '确定', callback: () => doSubmit()
      })
    }
  })
}

function setupCheatDetection() {
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && !cheating) {
      cheating = true
      cheatCount.value++
      request({
        url: `/api/student/exams/${examId}/cheat`, method: 'post'
      }).catch(() => {})
      ElMessage.warning(`警告：检测到切屏行为（第 ${cheatCount.value} 次）！请专注答题`)
      setTimeout(() => { cheating = false }, 2000)
    }
  })
}

onMounted(() => {
  enterExam()
  setupSocket()
  setupCheatDetection()
  // 监听滚动高亮当前题
  window.addEventListener('scroll', () => {
    const cards = document.querySelectorAll('.question-card')
    let closest = 0
    let minDist = Infinity
    cards.forEach((card, idx) => {
      const rect = card.getBoundingClientRect()
      const dist = Math.abs(rect.top - 100)
      if (dist < minDist) { minDist = dist; closest = idx }
    })
    currentIdx.value = closest
  })
})

onBeforeUnmount(() => {
  clearInterval(timerInterval)
  socket.emit('leave_exam', { exam_id: examId })
  socket.off('exam_ended')
})
</script>

<style scoped>
.exam-taking { position: relative; }
.exam-topbar {
  position: sticky; top: 0; z-index: 100;
  display: flex; justify-content: space-between; align-items: center;
  background: #fff; padding: 16px 24px; border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px;
}
.exam-info h3 { margin-bottom: 4px; }
.exam-info span { color: #909399; font-size: 14px; }
.countdown-box { text-align: center; }
.countdown-label { display: block; font-size: 13px; color: #909399; }
.countdown-time { font-size: 32px; font-weight: 700; color: #303133; font-family: monospace; }
.countdown-time.time-danger { color: #f56c6c; animation: pulse 1s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.5} }

.question-card { margin-bottom: 16px; }
.question-card.question-active { border-color: #409eff; }
.q-header { display: flex; align-items: center; gap: 10px; }
.q-num { font-weight: 600; }
.q-score { color: #909399; margin-left: auto; }
.q-content { font-size: 16px; line-height: 1.8; margin-bottom: 16px; }
.q-options { display: flex; flex-direction: column; gap: 10px; }
.q-option-item { padding: 8px 12px; border-radius: 6px; transition: background .2s; }
.q-option-item:hover { background: #f5f7fa; }

.submit-area { text-align: center; padding: 24px 0 40px; }
.submit-hint { display: block; color: #e6a23c; font-size: 13px; margin-top: 8px; }

.answer-sheet { position: sticky; top: 100px; }
.sheet-grid { display: flex; flex-wrap: wrap; gap: 8px; }
.sheet-item {
  width: 36px; height: 36px; border-radius: 6px;
  display: flex; align-items: center; justify-content: center;
  border: 1px solid #dcdfe6; cursor: pointer; font-size: 14px;
  transition: all .2s;
}
.sheet-item:hover { border-color: #409eff; }
.sheet-item.sheet-done { background: #ecf5ff; border-color: #409eff; color: #409eff; }
.sheet-item.sheet-current { background: #409eff; border-color: #409eff; color: #fff; }
.sheet-legend { display: flex; gap: 16px; align-items: center; font-size: 13px; color: #909399; }
.dot { display: inline-block; width: 12px; height: 12px; border-radius: 3px; border: 1px solid #dcdfe6; margin-right: 4px; vertical-align: middle; }
.dot.done { background: #ecf5ff; border-color: #409eff; }
.dot.current { background: #409eff; border-color: #409eff; }
</style>
