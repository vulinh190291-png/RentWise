import {readingScroll,rememberReadingScroll} from './readingScroll'
import {safeReturnTarget} from './returnTarget'
import { createRouter, createWebHistory } from 'vue-router'
const Training = () => import('../views/training/Training.vue')
const Login = () => import('../views/auth/Login.vue')
const Register = () => import('../views/auth/Register.vue')
const Dashboard = () => import('../views/dashboard/Dashboard.vue')
const Diagnosis = () => import('../views/diagnosis/Diagnosis.vue')
const Results = () => import('../views/results/Results.vue')
const Assessment = () => import('../views/assessment/Assessment.vue')

const router = createRouter({
    history: createWebHistory(),
    scrollBehavior:readingScroll,
    routes: [
        {path:'/search',name:'content-search',component:()=>import('../views/search/Search.vue')},
        {path:'/compare',name:'compare',component:()=>import('../views/compare/Compare.vue')},
        {path:'/living',name:'living',component:()=>import('../views/living/Living.vue')},
        {path:'/living/:slug',name:'living-article',component:()=>import('../views/living/LivingArticle.vue')},
        {path: "/explore/stories/:cityId", name: "city-story", component: () => import("../views/explore/CityStoryPage.vue")},
        {
            path: '/explore',
            name: 'explore',
            component: () => import('../views/explore/Explore.vue'),
        },
        {
            path: '/',
            name: 'home',
            component: () => import('../views/home/Home.vue'),
        },
        {
            path: '/login',
            name: 'login',
            component: Login,
        },
        {
            path: '/register',
            name: 'register',
            component: Register,
        },
        {
            path: '/dashboard',
            name: 'dashboard',
            component: Dashboard,
            meta: {
                requiresAuth: true,
            },
        },
        {
            path: '/diagnosis',
            name: 'diagnosis',
            component: Diagnosis,
            meta: {
                requiresAuth: true,
            },
        },
        {
            path: '/results',
            name: 'results',
            component: Results,
            meta: {
                requiresAuth: true,
            },
        },
        {
            path: '/training',
            name: 'training',
            component: Training,
            meta: {
                requiresAuth: true,
            },
        },
        {
            path: '/assessment',
            name: 'assessment',
            component: Assessment,
            meta: {
                requiresAuth: true,
            },
        },
        {
            path: '/:pathMatch(.*)*',
            redirect: '/login',
        },
    ],
})

rememberReadingScroll(router)

router.beforeEach((to) => {
    const token = sessionStorage.getItem('rentwise_access_token')

    if (to.meta.requiresAuth && !token) {
        return { name: 'login', query: {redirect: to.fullPath} }
    }

    if ((to.name === 'login' || to.name === 'register') && token) {
        return safeReturnTarget(to.query.redirect, router)
    }
})

export default router
