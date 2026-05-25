<template>
  <div>
    <div class="page-header">
      <h3>题库管理</h3>
      <el-space>
        <el-button type="primary" @click="openEditor()"><el-icon><Plus /></el-icon> 添加题目</el-button>
        <el-button type="danger" :disabled="selectedIds.length === 0" @click="handleBatchDelete">批量删除</el-button>
      </el-space>
    </div>

    <el-card>
      <div class="filter-bar">
        <el-input v-model="keyword" placeholder="搜索题目..." clearable style="width:260px" @input="searchDebounce" />
        <el-select v-model="typeFilter" placeholder="题目类型" clearable style="width:150px" @change="fetchData">
          <el-option label="单选题" value="single" />
          <el-option label="多选题" value="multiple" />
          <el-option label="判断题" value="judge" />
          <el-option label="填空题" value="fill" />
        </el-select>
      </div>

      <el-table :data="list" stripe @selection-change="handleSelectionChange" v-loading="loading">
        <el-table-column type="selection" width="50" />
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="content" label="题目内容" min-width="280" show-overflow-tooltip />
        <el-table-column label="类型" width="100">
          <template #default="{row}">{{ typeMap[row.type] }}</template>
        </el-table-column>
        <el-table-column prop="score" label="分值" width="80" />
        <el-table-column label="操作" width="160">
          <template #default="{row}">
            <el-button type="primary" text size="small" @click="openEditor(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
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

    <!-- 题目编辑器弹窗 -->
    <el-dialog :title="editingId ? '编辑题目' : '添加题目'" v-model="editorVisible" width="680px" destroy-on-close>
      <el-form :model="editorForm" :rules="editorRules" ref="editorFormRef" label-position="top">
        <el-form-item label="题目类型" prop="type">
          <el-radio-group v-model="editorForm.type">
            <el-radio value="single">单选题</el-radio>
            <el-radio value="multiple">多选题</el-radio>
            <el-radio value="judge">判断题</el-radio>
            <el-radio value="fill">填空题</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="题目内容" prop="content">
          <el-input v-model="editorForm.content" type="textarea" :rows="3" placeholder="请输入题目内容" />
        </el-form-item>
        <el-form-item v-if="editorForm.type !== 'fill'" label="选项" prop="options">
          <div v-for="(opt, idx) in editorForm.options" :key="idx" style="display:flex;gap:8px;margin-bottom:8px;">
            <span style="line-height:32px;">{{ labels[idx] }}.</span>
            <el-input v-model="editorForm.options[idx]" placeholder="选项内容" />
            <el-button type="danger" :icon="Delete" circle size="small" @click="editorForm.options.splice(idx,1)" :disabled="editorForm.options.length <= 2" />
          </div>
          <el-button v-if="editorForm.options.length < 8" type="primary" text size="small" @click="editorForm.options.push('')">+ 添加选项</el-button>
        </el-form-item>
        <el-form-item label="正确答案" prop="answer">
          <template v-if="editorForm.type === 'fill'">
            <el-input v-model="editorForm.answerStr" placeholder="请输入正确答案" />
          </template>
          <template v-else-if="editorForm.type === 'multiple'">
            <el-checkbox-group v-model="editorForm.answer">
              <el-checkbox v-for="(opt, idx) in editorForm.options" :key="idx" :value="opt" :disabled="!opt">
                {{ labels[idx] }}. {{ opt || '(空)' }}
              </el-checkbox>
            </el-checkbox-group>
          </template>
          <template v-else>
            <el-radio-group v-model="editorForm.answer[0]">
              <el-radio v-for="(opt, idx) in editorForm.options" :key="idx" :value="opt" :disabled="!opt">
                {{ labels[idx] }}. {{ opt || '(空)' }}
              </el-radio>
            </el-radio-group>
          </template>
        </el-form-item>
        <el-form-item label="分值" prop="score">
          <el-input-number v-model="editorForm.score" :min="1" :max="100" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editorVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Delete } from '@element-plus/icons-vue'
import request from '../../utils/request'

const typeMap = { single: '单选', multiple: '多选', judge: '判断', fill: '填空' }
const labels = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']

const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const typeFilter = ref('')
const loading = ref(false)
const selectedIds = ref([])
const editorVisible = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const editorFormRef = ref(null)

const editorForm = reactive({
  type: 'single', content: '', options: ['', '', '', ''], answer: [], answerStr: '', score: 5
})

const editorRules = {
  type: [{ required: true }],
  content: [{ required: true, message: '请输入题目内容', trigger: 'blur' }]
}

let searchTimer = null
function searchDebounce() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { page.value = 1; fetchData() }, 400)
}

async function fetchData() {
  loading.value = true
  try {
    const res = await request({
      url: '/api/questions', method: 'get',
      params: { page: page.value, pageSize: pageSize.value, keyword: keyword.value, type: typeFilter.value || undefined }
    })
    list.value = res.data.list
    total.value = res.data.total
  } catch (e) { /* */ }
  finally { loading.value = false }
}

function handleSelectionChange(rows) { selectedIds.value = rows.map(r => r.id) }

async function handleDelete(id) {
  await request({ url: `/api/questions/${id}`, method: 'delete' })
  ElMessage.success('删除成功')
  fetchData()
}

async function handleBatchDelete() {
  await request({ url: '/api/questions/batch-delete', method: 'post', data: { ids: selectedIds.value } })
  ElMessage.success('批量删除成功')
  selectedIds.value = []
  fetchData()
}

function openEditor(row) {
  editingId.value = row ? row.id : null
  if (row) {
    editorForm.type = row.type
    editorForm.content = row.content
    editorForm.options = row.options ? [...row.options] : ['', '', '', '']
    editorForm.answer = row.answer ? [...row.answer] : []
    editorForm.answerStr = row.answer ? row.answer[0] || '' : ''
    editorForm.score = row.score
  } else {
    editorForm.type = 'single'
    editorForm.content = ''
    editorForm.options = ['', '', '', '']
    editorForm.answer = []
    editorForm.answerStr = ''
    editorForm.score = 5
  }
  editorVisible.value = true
}

async function handleSave() {
  const valid = await editorFormRef.value.validate().catch(() => false)
  if (!valid) return

  // Validate answer
  if (editorForm.type !== 'fill' && editorForm.type !== 'judge') {
    if (editorForm.answer.length === 0) { ElMessage.warning('请选择正确答案'); return }
  }
  if (editorForm.type === 'fill' && !editorForm.answerStr.trim()) { ElMessage.warning('请输入正确答案'); return }

  const data = {
    type: editorForm.type,
    content: editorForm.content,
    options: editorForm.type === 'fill' ? null : editorForm.options.filter(o => o),
    answer: editorForm.type === 'fill' ? [editorForm.answerStr.trim()] : editorForm.answer,
    score: editorForm.score
  }

  submitting.value = true
  try {
    if (editingId.value) {
      await request({ url: `/api/questions/${editingId.value}`, method: 'put', data })
      ElMessage.success('修改成功')
    } else {
      await request({ url: '/api/questions', method: 'post', data })
      ElMessage.success('添加成功')
    }
    editorVisible.value = false
    fetchData()
  } catch (e) { /* */ }
  finally { submitting.value = false }
}

onMounted(fetchData)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
</style>
