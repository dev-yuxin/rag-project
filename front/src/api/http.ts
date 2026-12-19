import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({ baseURL: '/api', timeout: 30000 })

// 后端约定：HTTP 200 + success=false 为业务错误，message 为面向用户的文案
http.interceptors.response.use(
  (response) => {
    const data = response.data
    if (data?.success === false) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message))
    }
    return data
  },
  (error) => {
    // 非业务错误（422/500/超时等）无 message 字段，兜底为面向用户的中文文案
    const message = error.response?.data?.message || '网络异常，请稍后重试'
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  },
)

export default http
