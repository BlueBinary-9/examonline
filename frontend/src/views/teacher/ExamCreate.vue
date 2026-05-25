<template>
  <div>
    <div class="page-header">
      <h3>{{ isEdit ? '编辑考试' : '创建考试' }}</h3>
      <el-button @click="$router.back()">返回</el-button>
    </div>

    <el-card>
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px" style="max-width:700px;">
        <el-form-item label="考试名称" prop="title">
          <el-input v-model="form.title" placeholder="请输入考试名称" />
        </el-form-item>
        <el-form-item label="考试说明" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="考试说明（可选）" />
        </el-form-item>
        <el-form-item label="考试时长" prop="duration">
          <el-input-number v-model="form.duration" :min="1" :max="300" /> 分钟
        </el-form-item>
        <el-form-item label="选择题目" prop="question_ids">
          <div class="question-pick-area">
            <div class="pick-header">
              <el-input v-model="qSearch" placeholder="搜索题目..." clearable style="width:260px" />
              <el-select v-model="qType" placeholder="按类型筛选" clearable style="width:140px">
                <el-option label="单选" value="single" />
                <el-option label="多选" value="multiple" />
                <el-option label="判断" value="judge" />
                <el-option label="填空" value="fill" />
              </el-select>
            </div>
            <el-table
              :data="filteredQuestions"
              stripe
              max-height="400"
              @selection-change="handleSelect"
              ref="qTable"
            >
              <el-table-column type="selection" width="50" />
              <el-table-column prop="id" label="ID" width="70" />
              <el-table-column prop="content" label="内容" min-width="240" show-overflow-tooltip />
              <el-table-column label="类型" width="80">
                <template #default="{row}">{{ {single:'单选',multiple:'多选',judge:'判断',fill:'填空'}[row.type] }}</template>
              </el-table-column>
              <el-table-column prop="score" label="分值" width="70" />
            </el-table>
            <p style="margin-top:8px;color:#909399;">
              已选 {{ form.question_ids.length }} 题，总分：{{ selectedTotalScore }} 分
            </p>
          </div>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="submitting" @click="handleSubmit">
            {{ isEdit ? '保存修改' : '创建考试' }}
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../../utils/request'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const examId = computed(() => route.params.id)

const formRef = ref(null)
const qTable = ref(null)
const submitting = ref(false)
const allQuestions = ref([])
const qSearch = ref('')
const qType = ref('')
const selectedQuestions = ref([])

const form = reactive({
  title: '', description: '', duration: 60, question_ids: []
})

const rules = {
  title: [{ required: true, message: '请输入考试名称', trigger: 'blur' }],
  question_ids: [{ type: 'array', min: 1, message: '请至少选择一道题', trigger: 'change' }]
}

const filteredQuestions = computed(() => {
  let qs = allQuestions.value
  if (qSearch.value) qs = qs.filter(q => q.content.includes(qSearch.value))
  if (qType.value) qs = qs.filter(q => q.type === qType.value)
  return qs
})

const selectedTotalScore = computed(() => selectedQuestions.value.reduce((s, q) => s + q.score, 0))

function handleSelect(rows) {
  selectedQuestions.value = rows
  form.question_ids = rows.map(r => r.id)
}

async function loadAllQuestions() {
  const res = await request({ url: '/api/questions', method: 'get', params: { pageSize: 9999 } })
  allQuestions.value = res.data.list
}

async function loadExam() {
  const res = await request({ url: `/api/exams/${examId.value}`, method: 'get' })
  const exam = res.data
  form.title = exam.title
  form.description = exam.description
  form.duration = exam.duration
  form.question_ids = (exam.questions || []).map(q => q.id)
  selectedQuestions.value = (exam.questions || [])
  await nextTick()
  // 勾选已选题目
  if (qTable.value) {
    form.question_ids.forEach(qid => {
      const row = allQuestions.value.find(q => q.id === qid)
      if (row) qTable.value.toggleRowSelection(row, true)
    })
  }
}

async function handleSubmit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    if (isEdit.value) {
      await request({ url: `/api/exams/${examId.value}`, method: 'put', data: form })
      ElMessage.success('修改成功')
    } else {
      await request({ url: '/api/exams', method: 'post', data: form })
      ElMessage.success('创建成功')
    }
    router.push('/teacher/exams')
  } catch (e) { /* */ }
  finally { submitting.value = false }
}

onMounted(async () => {
  await loadAllQuestions()
  if (isEdit.value) await loadExam()
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.pick-header { display: flex; gap: 12px; margin-bottom: 12px; }
.question-pick-area { width: 100%; }
</style>
