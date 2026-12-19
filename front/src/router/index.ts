import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/offline' },
    { path: '/offline', component: () => import('../views/OfflineView.vue') },
    { path: '/online', component: () => import('../views/OnlineView.vue') },
  ],
})

export default router
