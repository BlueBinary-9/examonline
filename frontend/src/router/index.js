import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
    meta: { title: '注册' }
  },
  {
    path: '/teacher/dashboard',
    name: 'TeacherDashboard',
    component: () => import('../views/teacher/Dashboard.vue'),
    meta: { title: '教师首页', role: 'teacher' }
  },
  {
    path: '/teacher/questions',
    name: 'QuestionBank',
    component: () => import('../views/teacher/QuestionBank.vue'),
    meta: { title: '题库管理', role: 'teacher' }
  },
  {
    path: '/teacher/exams',
    name: 'ExamList',
    component: () => import('../views/teacher/ExamList.vue'),
    meta: { title: '考试管理', role: 'teacher' }
  },
  {
    path: '/teacher/exam/create',
    name: 'ExamCreate',
    component: () => import('../views/teacher/ExamCreate.vue'),
    meta: { title: '创建考试', role: 'teacher' }
  },
  {
    path: '/teacher/exam/:id/edit',
    name: 'ExamEdit',
    component: () => import('../views/teacher/ExamCreate.vue'),
    meta: { title: '编辑考试', role: 'teacher' }
  },
  {
    path: '/teacher/exam/:id/monitor',
    name: 'ExamMonitor',
    component: () => import('../views/teacher/ExamMonitor.vue'),
    meta: { title: '监考大屏', role: 'teacher' }
  },
  {
    path: '/teacher/exam/:id/results',
    name: 'ExamResults',
    component: () => import('../views/teacher/ExamResults.vue'),
    meta: { title: '成绩统计', role: 'teacher' }
  },
  {
    path: '/student/dashboard',
    name: 'StudentDashboard',
    component: () => import('../views/student/Dashboard.vue'),
    meta: { title: '学生首页', role: 'student' }
  },
  {
    path: '/student/exam/:id',
    name: 'ExamTaking',
    component: () => import('../views/student/ExamTaking.vue'),
    meta: { title: '考试答题', role: 'student' }
  },
  {
    path: '/student/results',
    name: 'MyResults',
    component: () => import('../views/student/MyResults.vue'),
    meta: { title: '我的成绩', role: 'student' }
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/login'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = to.meta.title || '在线考试系统'
  const token = localStorage.getItem('token')
  const userStr = localStorage.getItem('user')
  let user = null
  try { user = JSON.parse(userStr) } catch (e) { /* ignore */ }

  if (to.path === '/login' || to.path === '/register') {
    if (token && user) {
      next(user.role === 'teacher' ? '/teacher/dashboard' : '/student/dashboard')
    } else {
      next()
    }
    return
  }

  if (!token || !user) {
    next('/login')
    return
  }

  if (to.meta.role && to.meta.role !== user.role) {
    next(user.role === 'teacher' ? '/teacher/dashboard' : '/student/dashboard')
    return
  }

  next()
})

export default router
