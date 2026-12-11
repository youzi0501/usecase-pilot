import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomeView },
    { path: '/projects', component: () => import('../views/ProjectsView.vue') },
    { path: '/projects/:projectId/stories', component: () => import('../views/StoriesView.vue') },
    { path: '/projects/:projectId/stories/:storyId', component: () => import('../views/StoryDetailView.vue') },
    { path: '/stories', redirect: '/projects' },
  ],
})

export default router
