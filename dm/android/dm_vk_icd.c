/* dm_vk_icd.c —— Vulkan 驱动切换：系统 Adreno 驱动 / 内置 Turnip
 *
 * 背景：Android 的 libvulkan.so 是精简 SPHAL loader，只加载 /vendor 里固定的原厂驱动，
 *       不认 VK_ICD_FILENAMES；bind mount 又受 mount namespace 隔离影响。
 *       所以需要一个 app 内的装载器：直接 dlopen 驱动 .so，从 HAL 入口（HMI）
 *       取 GetInstanceProcAddr，再把引擎所有 vk* 调用接到这张表上。
 *
 * 默认行为：用系统 loader（原厂驱动），与本改动之前完全一致。
 * 只有环境变量 DM_VK_DRIVER 指定路径时才加载内置驱动。
 */
#include "dm_vk_dispatch.h"

#include <adrenotools/driver.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---- 函数表实体 ---- */
PFN_vkAcquireNextImageKHR dm_p_vkAcquireNextImageKHR;
PFN_vkAllocateCommandBuffers dm_p_vkAllocateCommandBuffers;
PFN_vkAllocateDescriptorSets dm_p_vkAllocateDescriptorSets;
PFN_vkAllocateMemory dm_p_vkAllocateMemory;
PFN_vkBeginCommandBuffer dm_p_vkBeginCommandBuffer;
PFN_vkBindBufferMemory dm_p_vkBindBufferMemory;
PFN_vkBindImageMemory dm_p_vkBindImageMemory;
PFN_vkCmdBeginQuery dm_p_vkCmdBeginQuery;
PFN_vkCmdBeginRenderPass dm_p_vkCmdBeginRenderPass;
PFN_vkCmdBindDescriptorSets dm_p_vkCmdBindDescriptorSets;
PFN_vkCmdBindIndexBuffer dm_p_vkCmdBindIndexBuffer;
PFN_vkCmdBindPipeline dm_p_vkCmdBindPipeline;
PFN_vkCmdBindVertexBuffers dm_p_vkCmdBindVertexBuffers;
PFN_vkCmdBlitImage dm_p_vkCmdBlitImage;
PFN_vkCmdClearAttachments dm_p_vkCmdClearAttachments;
PFN_vkCmdClearColorImage dm_p_vkCmdClearColorImage;
PFN_vkCmdClearDepthStencilImage dm_p_vkCmdClearDepthStencilImage;
PFN_vkCmdCopyBuffer dm_p_vkCmdCopyBuffer;
PFN_vkCmdCopyBufferToImage dm_p_vkCmdCopyBufferToImage;
PFN_vkCmdCopyImage dm_p_vkCmdCopyImage;
PFN_vkCmdCopyImageToBuffer dm_p_vkCmdCopyImageToBuffer;
PFN_vkCmdCopyQueryPoolResults dm_p_vkCmdCopyQueryPoolResults;
PFN_vkCmdDispatch dm_p_vkCmdDispatch;
PFN_vkCmdDraw dm_p_vkCmdDraw;
PFN_vkCmdDrawIndexed dm_p_vkCmdDrawIndexed;
PFN_vkCmdEndQuery dm_p_vkCmdEndQuery;
PFN_vkCmdEndRenderPass dm_p_vkCmdEndRenderPass;
PFN_vkCmdFillBuffer dm_p_vkCmdFillBuffer;
PFN_vkCmdPipelineBarrier dm_p_vkCmdPipelineBarrier;
PFN_vkCmdPushConstants dm_p_vkCmdPushConstants;
PFN_vkCmdResetQueryPool dm_p_vkCmdResetQueryPool;
PFN_vkCmdResolveImage dm_p_vkCmdResolveImage;
PFN_vkCmdSetScissor dm_p_vkCmdSetScissor;
PFN_vkCmdSetViewport dm_p_vkCmdSetViewport;
PFN_vkCmdWriteTimestamp dm_p_vkCmdWriteTimestamp;
PFN_vkCreateAndroidSurfaceKHR dm_p_vkCreateAndroidSurfaceKHR;
PFN_vkCreateBuffer dm_p_vkCreateBuffer;
PFN_vkCreateBufferView dm_p_vkCreateBufferView;
PFN_vkCreateCommandPool dm_p_vkCreateCommandPool;
PFN_vkCreateComputePipelines dm_p_vkCreateComputePipelines;
PFN_vkCreateDescriptorPool dm_p_vkCreateDescriptorPool;
PFN_vkCreateDescriptorSetLayout dm_p_vkCreateDescriptorSetLayout;
PFN_vkCreateDescriptorUpdateTemplate dm_p_vkCreateDescriptorUpdateTemplate;
PFN_vkCreateDevice dm_p_vkCreateDevice;
PFN_vkCreateFence dm_p_vkCreateFence;
PFN_vkCreateFramebuffer dm_p_vkCreateFramebuffer;
PFN_vkCreateGraphicsPipelines dm_p_vkCreateGraphicsPipelines;
PFN_vkCreateImage dm_p_vkCreateImage;
PFN_vkCreateImageView dm_p_vkCreateImageView;
PFN_vkCreateInstance dm_p_vkCreateInstance;
/* 引擎本身不调用它，但扩展过滤需要：手动补进表 */
PFN_vkEnumerateInstanceExtensionProperties dm_p_vkEnumerateInstanceExtensionProperties;
PFN_vkCreatePipelineCache dm_p_vkCreatePipelineCache;
PFN_vkCreatePipelineLayout dm_p_vkCreatePipelineLayout;
PFN_vkCreateQueryPool dm_p_vkCreateQueryPool;
PFN_vkCreateRenderPass dm_p_vkCreateRenderPass;
PFN_vkCreateSampler dm_p_vkCreateSampler;
PFN_vkCreateSemaphore dm_p_vkCreateSemaphore;
PFN_vkCreateShaderModule dm_p_vkCreateShaderModule;
PFN_vkCreateSwapchainKHR dm_p_vkCreateSwapchainKHR;
PFN_vkDestroyBuffer dm_p_vkDestroyBuffer;
PFN_vkDestroyBufferView dm_p_vkDestroyBufferView;
PFN_vkDestroyCommandPool dm_p_vkDestroyCommandPool;
PFN_vkDestroyDescriptorPool dm_p_vkDestroyDescriptorPool;
PFN_vkDestroyDescriptorSetLayout dm_p_vkDestroyDescriptorSetLayout;
PFN_vkDestroyDescriptorUpdateTemplate dm_p_vkDestroyDescriptorUpdateTemplate;
PFN_vkDestroyDevice dm_p_vkDestroyDevice;
PFN_vkDestroyFence dm_p_vkDestroyFence;
PFN_vkDestroyFramebuffer dm_p_vkDestroyFramebuffer;
PFN_vkDestroyImage dm_p_vkDestroyImage;
PFN_vkDestroyImageView dm_p_vkDestroyImageView;
PFN_vkDestroyInstance dm_p_vkDestroyInstance;
PFN_vkDestroyPipeline dm_p_vkDestroyPipeline;
PFN_vkDestroyPipelineCache dm_p_vkDestroyPipelineCache;
PFN_vkDestroyPipelineLayout dm_p_vkDestroyPipelineLayout;
PFN_vkDestroyQueryPool dm_p_vkDestroyQueryPool;
PFN_vkDestroyRenderPass dm_p_vkDestroyRenderPass;
PFN_vkDestroySampler dm_p_vkDestroySampler;
PFN_vkDestroySemaphore dm_p_vkDestroySemaphore;
PFN_vkDestroyShaderModule dm_p_vkDestroyShaderModule;
PFN_vkDestroySurfaceKHR dm_p_vkDestroySurfaceKHR;
PFN_vkDestroySwapchainKHR dm_p_vkDestroySwapchainKHR;
PFN_vkDeviceWaitIdle dm_p_vkDeviceWaitIdle;
PFN_vkEndCommandBuffer dm_p_vkEndCommandBuffer;
PFN_vkEnumerateDeviceExtensionProperties dm_p_vkEnumerateDeviceExtensionProperties;
PFN_vkEnumeratePhysicalDevices dm_p_vkEnumeratePhysicalDevices;
PFN_vkFlushMappedMemoryRanges dm_p_vkFlushMappedMemoryRanges;
PFN_vkFreeMemory dm_p_vkFreeMemory;
PFN_vkGetBufferMemoryRequirements dm_p_vkGetBufferMemoryRequirements;
PFN_vkGetDeviceProcAddr dm_p_vkGetDeviceProcAddr;
PFN_vkGetDeviceQueue dm_p_vkGetDeviceQueue;
PFN_vkGetFenceStatus dm_p_vkGetFenceStatus;
PFN_vkGetImageMemoryRequirements dm_p_vkGetImageMemoryRequirements;
PFN_vkGetPhysicalDeviceFeatures dm_p_vkGetPhysicalDeviceFeatures;
PFN_vkGetPhysicalDeviceFeatures2 dm_p_vkGetPhysicalDeviceFeatures2;
PFN_vkGetPhysicalDeviceFormatProperties dm_p_vkGetPhysicalDeviceFormatProperties;
PFN_vkGetPhysicalDeviceFormatProperties2 dm_p_vkGetPhysicalDeviceFormatProperties2;
PFN_vkGetPhysicalDeviceImageFormatProperties dm_p_vkGetPhysicalDeviceImageFormatProperties;
PFN_vkGetPhysicalDeviceMemoryProperties dm_p_vkGetPhysicalDeviceMemoryProperties;
PFN_vkGetPhysicalDeviceProperties dm_p_vkGetPhysicalDeviceProperties;
PFN_vkGetPhysicalDeviceProperties2 dm_p_vkGetPhysicalDeviceProperties2;
PFN_vkGetPhysicalDeviceQueueFamilyProperties dm_p_vkGetPhysicalDeviceQueueFamilyProperties;
PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR dm_p_vkGetPhysicalDeviceSurfaceCapabilitiesKHR;
PFN_vkGetPhysicalDeviceSurfaceFormatsKHR dm_p_vkGetPhysicalDeviceSurfaceFormatsKHR;
PFN_vkGetPhysicalDeviceSurfaceSupportKHR dm_p_vkGetPhysicalDeviceSurfaceSupportKHR;
PFN_vkGetPipelineCacheData dm_p_vkGetPipelineCacheData;
PFN_vkGetQueryPoolResults dm_p_vkGetQueryPoolResults;
PFN_vkGetSwapchainImagesKHR dm_p_vkGetSwapchainImagesKHR;
PFN_vkInvalidateMappedMemoryRanges dm_p_vkInvalidateMappedMemoryRanges;
PFN_vkMapMemory dm_p_vkMapMemory;
PFN_vkQueuePresentKHR dm_p_vkQueuePresentKHR;
PFN_vkQueueSubmit dm_p_vkQueueSubmit;
PFN_vkQueueWaitIdle dm_p_vkQueueWaitIdle;
PFN_vkResetCommandBuffer dm_p_vkResetCommandBuffer;
PFN_vkResetCommandPool dm_p_vkResetCommandPool;
PFN_vkResetFences dm_p_vkResetFences;
PFN_vkUnmapMemory dm_p_vkUnmapMemory;
PFN_vkUpdateDescriptorSetWithTemplate dm_p_vkUpdateDescriptorSetWithTemplate;
PFN_vkUpdateDescriptorSets dm_p_vkUpdateDescriptorSets;
PFN_vkWaitForFences dm_p_vkWaitForFences;

/* ---- 内部状态 ---- */
static void *g_lib;
static PFN_vkGetInstanceProcAddr g_gipa;
static PFN_vkGetDeviceProcAddr  g_gdpa;
static int  g_custom;
static char g_name[160];

/* Android HAL 结构（hardware/hardware.h + hardware/hwvulkan.h）。
 * 关键：驱动导出的 HMI 是一个 hw_module_t（模块），不是设备；
 *       必须先调 methods->open(module, "vk0", &device) 才拿到 hwvulkan_device_t，
 *       设备的 GetInstanceProcAddr / CreateInstance 在设备结构里。
 * 参考 ncnn simplevk.cpp 的 load_vulkan_android 实现。 */
typedef struct dm_hw_module_methods {
    int (*open)(const void *module, const char *id, void **device);
} dm_hw_module_methods;

typedef struct dm_hw_module {
    uint32_t tag;                          /* +0  */
    uint16_t module_api_version;           /* +4  */
    uint16_t hal_api_version;              /* +6  */
    const char *id;                        /* +8  */
    const char *name;                      /* +16 */
    const char *author;                    /* +24 */
    const dm_hw_module_methods *methods;    /* +32 */
    void *dso;                             /* +40 */
    uint32_t reserved[32 - 7];             /* +48 */
} dm_hw_module;

typedef struct dm_hwvulkan_device {
    uint32_t tag, version;                 /* +0  */
    void *module;                          /* +8  */
    uint32_t reserved[12];                 /* +16 */
    int (*close)(void *);                  /* +64 */
    uint32_t hal_id;                       /* +72 */
    PFN_vkVoidFunction (*EnumerateInstanceExtensionProperties)(const char *, uint32_t *, void *);  /* +80 */
    PFN_vkVoidFunction (*CreateInstance)(const void *, const void *, void *);                      /* +88 */
    PFN_vkGetInstanceProcAddr GetInstanceProcAddr;                                                /* +96 */
} dm_hwvulkan_device;

static const struct { const char *n; void **p; } g_fns[] = {
    { "vkAcquireNextImageKHR", (void **)&dm_p_vkAcquireNextImageKHR },
    { "vkAllocateCommandBuffers", (void **)&dm_p_vkAllocateCommandBuffers },
    { "vkAllocateDescriptorSets", (void **)&dm_p_vkAllocateDescriptorSets },
    { "vkAllocateMemory", (void **)&dm_p_vkAllocateMemory },
    { "vkBeginCommandBuffer", (void **)&dm_p_vkBeginCommandBuffer },
    { "vkBindBufferMemory", (void **)&dm_p_vkBindBufferMemory },
    { "vkBindImageMemory", (void **)&dm_p_vkBindImageMemory },
    { "vkCmdBeginQuery", (void **)&dm_p_vkCmdBeginQuery },
    { "vkCmdBeginRenderPass", (void **)&dm_p_vkCmdBeginRenderPass },
    { "vkCmdBindDescriptorSets", (void **)&dm_p_vkCmdBindDescriptorSets },
    { "vkCmdBindIndexBuffer", (void **)&dm_p_vkCmdBindIndexBuffer },
    { "vkCmdBindPipeline", (void **)&dm_p_vkCmdBindPipeline },
    { "vkCmdBindVertexBuffers", (void **)&dm_p_vkCmdBindVertexBuffers },
    { "vkCmdBlitImage", (void **)&dm_p_vkCmdBlitImage },
    { "vkCmdClearAttachments", (void **)&dm_p_vkCmdClearAttachments },
    { "vkCmdClearColorImage", (void **)&dm_p_vkCmdClearColorImage },
    { "vkCmdClearDepthStencilImage", (void **)&dm_p_vkCmdClearDepthStencilImage },
    { "vkCmdCopyBuffer", (void **)&dm_p_vkCmdCopyBuffer },
    { "vkCmdCopyBufferToImage", (void **)&dm_p_vkCmdCopyBufferToImage },
    { "vkCmdCopyImage", (void **)&dm_p_vkCmdCopyImage },
    { "vkCmdCopyImageToBuffer", (void **)&dm_p_vkCmdCopyImageToBuffer },
    { "vkCmdCopyQueryPoolResults", (void **)&dm_p_vkCmdCopyQueryPoolResults },
    { "vkCmdDispatch", (void **)&dm_p_vkCmdDispatch },
    { "vkCmdDraw", (void **)&dm_p_vkCmdDraw },
    { "vkCmdDrawIndexed", (void **)&dm_p_vkCmdDrawIndexed },
    { "vkCmdEndQuery", (void **)&dm_p_vkCmdEndQuery },
    { "vkCmdEndRenderPass", (void **)&dm_p_vkCmdEndRenderPass },
    { "vkCmdFillBuffer", (void **)&dm_p_vkCmdFillBuffer },
    { "vkCmdPipelineBarrier", (void **)&dm_p_vkCmdPipelineBarrier },
    { "vkCmdPushConstants", (void **)&dm_p_vkCmdPushConstants },
    { "vkCmdResetQueryPool", (void **)&dm_p_vkCmdResetQueryPool },
    { "vkCmdResolveImage", (void **)&dm_p_vkCmdResolveImage },
    { "vkCmdSetScissor", (void **)&dm_p_vkCmdSetScissor },
    { "vkCmdSetViewport", (void **)&dm_p_vkCmdSetViewport },
    { "vkCmdWriteTimestamp", (void **)&dm_p_vkCmdWriteTimestamp },
    { "vkCreateAndroidSurfaceKHR", (void **)&dm_p_vkCreateAndroidSurfaceKHR },
    { "vkCreateBuffer", (void **)&dm_p_vkCreateBuffer },
    { "vkCreateBufferView", (void **)&dm_p_vkCreateBufferView },
    { "vkCreateCommandPool", (void **)&dm_p_vkCreateCommandPool },
    { "vkCreateComputePipelines", (void **)&dm_p_vkCreateComputePipelines },
    { "vkCreateDescriptorPool", (void **)&dm_p_vkCreateDescriptorPool },
    { "vkCreateDescriptorSetLayout", (void **)&dm_p_vkCreateDescriptorSetLayout },
    { "vkCreateDescriptorUpdateTemplate", (void **)&dm_p_vkCreateDescriptorUpdateTemplate },
    { "vkCreateDevice", (void **)&dm_p_vkCreateDevice },
    { "vkCreateFence", (void **)&dm_p_vkCreateFence },
    { "vkCreateFramebuffer", (void **)&dm_p_vkCreateFramebuffer },
    { "vkCreateGraphicsPipelines", (void **)&dm_p_vkCreateGraphicsPipelines },
    { "vkCreateImage", (void **)&dm_p_vkCreateImage },
    { "vkCreateImageView", (void **)&dm_p_vkCreateImageView },
    { "vkCreateInstance", (void **)&dm_p_vkCreateInstance },
    { "vkEnumerateInstanceExtensionProperties", (void **)&dm_p_vkEnumerateInstanceExtensionProperties },
    { "vkCreatePipelineCache", (void **)&dm_p_vkCreatePipelineCache },
    { "vkCreatePipelineLayout", (void **)&dm_p_vkCreatePipelineLayout },
    { "vkCreateQueryPool", (void **)&dm_p_vkCreateQueryPool },
    { "vkCreateRenderPass", (void **)&dm_p_vkCreateRenderPass },
    { "vkCreateSampler", (void **)&dm_p_vkCreateSampler },
    { "vkCreateSemaphore", (void **)&dm_p_vkCreateSemaphore },
    { "vkCreateShaderModule", (void **)&dm_p_vkCreateShaderModule },
    { "vkCreateSwapchainKHR", (void **)&dm_p_vkCreateSwapchainKHR },
    { "vkDestroyBuffer", (void **)&dm_p_vkDestroyBuffer },
    { "vkDestroyBufferView", (void **)&dm_p_vkDestroyBufferView },
    { "vkDestroyCommandPool", (void **)&dm_p_vkDestroyCommandPool },
    { "vkDestroyDescriptorPool", (void **)&dm_p_vkDestroyDescriptorPool },
    { "vkDestroyDescriptorSetLayout", (void **)&dm_p_vkDestroyDescriptorSetLayout },
    { "vkDestroyDescriptorUpdateTemplate", (void **)&dm_p_vkDestroyDescriptorUpdateTemplate },
    { "vkDestroyDevice", (void **)&dm_p_vkDestroyDevice },
    { "vkDestroyFence", (void **)&dm_p_vkDestroyFence },
    { "vkDestroyFramebuffer", (void **)&dm_p_vkDestroyFramebuffer },
    { "vkDestroyImage", (void **)&dm_p_vkDestroyImage },
    { "vkDestroyImageView", (void **)&dm_p_vkDestroyImageView },
    { "vkDestroyInstance", (void **)&dm_p_vkDestroyInstance },
    { "vkDestroyPipeline", (void **)&dm_p_vkDestroyPipeline },
    { "vkDestroyPipelineCache", (void **)&dm_p_vkDestroyPipelineCache },
    { "vkDestroyPipelineLayout", (void **)&dm_p_vkDestroyPipelineLayout },
    { "vkDestroyQueryPool", (void **)&dm_p_vkDestroyQueryPool },
    { "vkDestroyRenderPass", (void **)&dm_p_vkDestroyRenderPass },
    { "vkDestroySampler", (void **)&dm_p_vkDestroySampler },
    { "vkDestroySemaphore", (void **)&dm_p_vkDestroySemaphore },
    { "vkDestroyShaderModule", (void **)&dm_p_vkDestroyShaderModule },
    { "vkDestroySurfaceKHR", (void **)&dm_p_vkDestroySurfaceKHR },
    { "vkDestroySwapchainKHR", (void **)&dm_p_vkDestroySwapchainKHR },
    { "vkDeviceWaitIdle", (void **)&dm_p_vkDeviceWaitIdle },
    { "vkEndCommandBuffer", (void **)&dm_p_vkEndCommandBuffer },
    { "vkEnumerateDeviceExtensionProperties", (void **)&dm_p_vkEnumerateDeviceExtensionProperties },
    { "vkEnumeratePhysicalDevices", (void **)&dm_p_vkEnumeratePhysicalDevices },
    { "vkFlushMappedMemoryRanges", (void **)&dm_p_vkFlushMappedMemoryRanges },
    { "vkFreeMemory", (void **)&dm_p_vkFreeMemory },
    { "vkGetBufferMemoryRequirements", (void **)&dm_p_vkGetBufferMemoryRequirements },
    { "vkGetDeviceProcAddr", (void **)&dm_p_vkGetDeviceProcAddr },
    { "vkGetDeviceQueue", (void **)&dm_p_vkGetDeviceQueue },
    { "vkGetFenceStatus", (void **)&dm_p_vkGetFenceStatus },
    { "vkGetImageMemoryRequirements", (void **)&dm_p_vkGetImageMemoryRequirements },
    { "vkGetPhysicalDeviceFeatures", (void **)&dm_p_vkGetPhysicalDeviceFeatures },
    { "vkGetPhysicalDeviceFeatures2", (void **)&dm_p_vkGetPhysicalDeviceFeatures2 },
    { "vkGetPhysicalDeviceFormatProperties", (void **)&dm_p_vkGetPhysicalDeviceFormatProperties },
    { "vkGetPhysicalDeviceFormatProperties2", (void **)&dm_p_vkGetPhysicalDeviceFormatProperties2 },
    { "vkGetPhysicalDeviceImageFormatProperties", (void **)&dm_p_vkGetPhysicalDeviceImageFormatProperties },
    { "vkGetPhysicalDeviceMemoryProperties", (void **)&dm_p_vkGetPhysicalDeviceMemoryProperties },
    { "vkGetPhysicalDeviceProperties", (void **)&dm_p_vkGetPhysicalDeviceProperties },
    { "vkGetPhysicalDeviceProperties2", (void **)&dm_p_vkGetPhysicalDeviceProperties2 },
    { "vkGetPhysicalDeviceQueueFamilyProperties", (void **)&dm_p_vkGetPhysicalDeviceQueueFamilyProperties },
    { "vkGetPhysicalDeviceSurfaceCapabilitiesKHR", (void **)&dm_p_vkGetPhysicalDeviceSurfaceCapabilitiesKHR },
    { "vkGetPhysicalDeviceSurfaceFormatsKHR", (void **)&dm_p_vkGetPhysicalDeviceSurfaceFormatsKHR },
    { "vkGetPhysicalDeviceSurfaceSupportKHR", (void **)&dm_p_vkGetPhysicalDeviceSurfaceSupportKHR },
    { "vkGetPipelineCacheData", (void **)&dm_p_vkGetPipelineCacheData },
    { "vkGetQueryPoolResults", (void **)&dm_p_vkGetQueryPoolResults },
    { "vkGetSwapchainImagesKHR", (void **)&dm_p_vkGetSwapchainImagesKHR },
    { "vkInvalidateMappedMemoryRanges", (void **)&dm_p_vkInvalidateMappedMemoryRanges },
    { "vkMapMemory", (void **)&dm_p_vkMapMemory },
    { "vkQueuePresentKHR", (void **)&dm_p_vkQueuePresentKHR },
    { "vkQueueSubmit", (void **)&dm_p_vkQueueSubmit },
    { "vkQueueWaitIdle", (void **)&dm_p_vkQueueWaitIdle },
    { "vkResetCommandBuffer", (void **)&dm_p_vkResetCommandBuffer },
    { "vkResetCommandPool", (void **)&dm_p_vkResetCommandPool },
    { "vkResetFences", (void **)&dm_p_vkResetFences },
    { "vkUnmapMemory", (void **)&dm_p_vkUnmapMemory },
    { "vkUpdateDescriptorSetWithTemplate", (void **)&dm_p_vkUpdateDescriptorSetWithTemplate },
    { "vkUpdateDescriptorSets", (void **)&dm_p_vkUpdateDescriptorSets },
    { "vkWaitForFences", (void **)&dm_p_vkWaitForFences },
};

/* 填表：按 vkGetDeviceProcAddr(device) -> vkGetInstanceProcAddr(instance) 的顺序取。
 * 注意 vkGetInstanceProcAddr(NULL, ...) 只返回全局函数，所以 instance / device
 * 必须分别在创建后补填；已经填好的不覆盖成空。 */
static void dm_vk_fill(VkInstance inst, VkDevice dev) {
    int got = 0, miss = 0;
    for (size_t i = 0; i < sizeof g_fns / sizeof g_fns[0]; i++) {
        void *fn = NULL;
        if (dev && g_gdpa) fn = (void *)g_gdpa(dev, g_fns[i].n);
        if (!fn && g_gipa) fn = (void *)g_gipa(inst, g_fns[i].n);
        if (!fn && g_gipa && inst) fn = (void *)g_gipa(NULL, g_fns[i].n);
        if (fn) { *g_fns[i].p = fn; got++; }
        else if (*g_fns[i].p) { got++; }   /* 之前填过，沿用 */
        else { miss++; }
    }
    fprintf(stderr, "[vk] 函数表：填好 %d 个，缺 %d 个（%s）\n", got, miss,
            g_custom ? g_name : "系统驱动");
}

/* ---- 用系统 loader（原厂驱动，默认路径） ---- */
int dm_vk_dispatch_use_system(void) {
    g_lib = dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);
    if (!g_lib) { fprintf(stderr, "[vk] 打不开系统 libvulkan.so: %s\n", dlerror()); return -1; }
    g_gipa = (PFN_vkGetInstanceProcAddr)dlsym(g_lib, "vkGetInstanceProcAddr");
    if (!g_gipa) { fprintf(stderr, "[vk] 系统 loader 没有 vkGetInstanceProcAddr\n"); return -2; }
    g_gdpa = (PFN_vkGetDeviceProcAddr)g_gipa(NULL, "vkGetDeviceProcAddr");
    g_custom = 0; g_name[0] = 0;
    dm_vk_fill(NULL, NULL);
    return 0;
}

/* ---- 加载内置驱动（Turnip）：标准 ICD 入口或 HAL 入口 HMI ---- */
int dm_vk_dispatch_load_icd(const char *path) {
    /* 第一选择：走 AdrenoTools。
     * 它拿系统 libvulkan.so 作底，用 namespace bypass + hook 把驱动换成我们的，
     * 因此驱动内部对 libhardware / libcutils / gralloc 的私有依赖也能被接管。
     * 直接用 dlopen 加载驱动做不到这一点（namespace 隔离）。 */
    {
        Dl_info info;
        char libdir[1100] = {0};
        if (dladdr((void *)dm_vk_dispatch_load_icd, &info) && info.dli_fname) {
            snprintf(libdir, sizeof libdir, "%s", info.dli_fname);
            char *slash = strrchr(libdir, '/');
            if (slash) *slash = 0;
        }
        if (libdir[0]) {
            /* 支持两种写法：
             *   DM_VK_DRIVER=libvulkan_turnip.so            -> 用 lib 目录里的内置驱动
             *   DM_VK_DRIVER=/data/.../driver/xxx.so        -> 用外部文件（换驱动不必重打包）
             * AdrenoTools 是直接字符串拼接目录和名字，所以目录必须带结尾斜杠。 */
            const char *base = strrchr(path, '/');
            char drvdir[1200], tmpdir[1200];
            if (base) {
                size_t dlen = (size_t)(base - path);
                if (dlen >= sizeof drvdir - 1) dlen = sizeof drvdir - 2;
                memcpy(drvdir, path, dlen);
                drvdir[dlen] = '/';          /* AdrenoTools 直接拼接，目录必须带结尾斜杠 */
                drvdir[dlen + 1] = 0;
                base = base + 1;
            } else {
                snprintf(drvdir, sizeof drvdir, "%s/", libdir);
                base = path;
            }

            const char *t = getenv("DM_TEMP");
            snprintf(tmpdir, sizeof tmpdir, "%s", (t && *t) ? t : "/data/local/tmp");

            fprintf(stderr, "[vk] AdrenoTools：hook 目录 %s，驱动 %s%s\n", libdir, drvdir, base);
            void *h = adrenotools_open_libvulkan(RTLD_NOW, ADRENOTOOLS_DRIVER_CUSTOM,
                                                 tmpdir, libdir, drvdir, base, NULL, NULL);
            if (!h) {
                fprintf(stderr, "[vk] AdrenoTools 返回空，回退直接 dlopen\n");
            } else {
                PFN_vkGetInstanceProcAddr ga = (PFN_vkGetInstanceProcAddr)dlsym(h, "vkGetInstanceProcAddr");
                if (ga) {
                    g_lib = h;
                    g_gipa = ga;
                    g_gdpa = (PFN_vkGetDeviceProcAddr)ga(NULL, "vkGetDeviceProcAddr");
                    g_custom = 1;
                    snprintf(g_name, sizeof g_name, "%s", path);
                    /* 可选：强制 GPU 跑最高频（AdrenoTools 的 turbo）。默认关闭，DM_VK_TURBO=1 才开。
                     * Optional: force the GPU to its highest clocks (AdrenoTools turbo).
                     * Off by default; enable with DM_VK_TURBO=1. */
                    { const char *tb = getenv("DM_VK_TURBO");
                      if (tb && *tb && *tb != '0') {
                          adrenotools_set_turbo(true);
                          fprintf(stderr, "[vk] 已开启 GPU 满频（turbo）\n");
                      } }
                    dm_vk_fill(NULL, NULL);
                    return 0;
                }
                fprintf(stderr, "[vk] AdrenoTools 句柄里没有 vkGetInstanceProcAddr，回退直接 dlopen\n");
            }
        }
    }

    /* 第二选择：直接 dlopen（支持纯 ICD / 无私有依赖的构建） */
    g_lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!g_lib) { fprintf(stderr, "[vk] 打不开内置驱动 %s: %s\n", path, dlerror()); return -10; }

    PFN_vkGetInstanceProcAddr gipa =
        (PFN_vkGetInstanceProcAddr)dlsym(g_lib, "vk_icdGetInstanceProcAddr");
    if (!gipa) gipa = (PFN_vkGetInstanceProcAddr)dlsym(g_lib, "vkGetInstanceProcAddr");

    if (!gipa) {
        /* HMI 是模块（hw_module_t），要先 open 出设备 */
        dm_hw_module *mod = (dm_hw_module *)dlsym(g_lib, "HMI");
        if (!mod) { fprintf(stderr, "[vk] 内置驱动既无 ICD 入口也无 HMI\n"); return -11; }
        fprintf(stderr, "[vk] HMI 模块 tag=%#x id=%s methods=%p\n",
                mod->tag, mod->id ? mod->id : "(null)", (void *)mod->methods);
        if (!mod->methods || !mod->methods->open) {
            fprintf(stderr, "[vk] HMI 模块没有 methods->open\n"); return -13;
        }
        dm_hwvulkan_device *dev = NULL;
        int rc = mod->methods->open(mod, "vk0", (void **)&dev);
        if (rc != 0 || !dev) {
            fprintf(stderr, "[vk] HMI open(vk0) 失败 rc=%d dev=%p\n", rc, (void *)dev); return -14;
        }
        fprintf(stderr, "[vk] HMI 设备 tag=%#x hal_id=%u EEIP=%p CI=%p GIPA=%p\n",
                dev->tag, dev->hal_id, (void *)dev->EnumerateInstanceExtensionProperties,
                (void *)dev->CreateInstance, (void *)dev->GetInstanceProcAddr);
        {   /* 临时诊断：dump 设备结构前 192 字节，确认真实偏移 */
            unsigned char *bp = (unsigned char *)dev;
            for (int bi = 0; bi < 192; bi += 8) {
                unsigned long long bv; memcpy(&bv, bp + bi, 8);
                fprintf(stderr, "[vk]   dev+%3d = %#018llx\n", bi, bv);
            }
        }
        gipa = dev->GetInstanceProcAddr;
        if (!gipa) {
            /* 该构建的设备结构不是标准 hwvulkan_device_t（magic 为自定义 "TDWH"），
             * 函数指针实测落在 +112~+136。逐个候选自检：能用它取到全局函数才算对。 */
            uint64_t *q = (uint64_t *)dev;
            for (int k = 17; k >= 14 && !gipa; k--) {
                PFN_vkGetInstanceProcAddr c = (PFN_vkGetInstanceProcAddr)q[k];
                if (!c) continue;
                PFN_vkVoidFunction t = c(NULL, "vkEnumerateInstanceLayerProperties");
                if (!t) t = c(NULL, "vkCreateInstance");
                if (t) {
                    gipa = c;
                    fprintf(stderr, "[vk] 设备结构自检成功：GetInstanceProcAddr 在 +%d（试出 %p）\n", k * 8, (void *)t);
                }
            }
        }
    }
    if (!gipa) { fprintf(stderr, "[vk] 内置驱动没给 GetInstanceProcAddr\n"); return -12; }

    g_gipa = gipa;
    g_gdpa = (PFN_vkGetDeviceProcAddr)gipa(NULL, "vkGetDeviceProcAddr");
    g_custom = 1;
    snprintf(g_name, sizeof g_name, "%s", path);
    dm_vk_fill(NULL, NULL);
    return 0;
}

int dm_vk_dispatch_is_custom(void) { return g_custom; }
const char *dm_vk_dispatch_driver_name(void) { return g_custom ? g_name : NULL; }

/* ---- 启动时装表：默认系统驱动，DM_VK_DRIVER 指定才用内置 ---- */
int dm_vk_dispatch_boot(void) {
    const char *want = getenv("DM_VK_DRIVER");
    if (want && *want) {
        if (dm_vk_dispatch_load_icd(want) == 0) {
            fprintf(stderr, "[vk] 已切换内置驱动：%s\n", want);
            return 0;
        }
        fprintf(stderr, "[vk] 内置驱动装载失败，回退系统驱动\n");
    }
    if (dm_vk_dispatch_use_system() != 0) return -1;
    return 0;
}

/* ---- vkCreateInstance 包装：建完实例后补填 instance 级函数 ---- */
/* 创建实例前把「驱动不提供的实例扩展」剔掉。
 * 原厂 Adreno 驱动带一批 QCOM 专有扩展，Turnip 没有；引擎的启用列表是固定的，
 * 直接照搬会拿到 VK_ERROR_EXTENSION_NOT_PRESENT(-7)。
 * 只删不支持的，其余原样保留，并打日志说明删了哪些。 */
VkResult dm_vk_CreateInstance(const VkInstanceCreateInfo *pCreateInfo,
                              const VkAllocationCallbacks *pAllocator, VkInstance *pInstance) {
    if (!dm_p_vkCreateInstance) return VK_ERROR_INITIALIZATION_FAILED;

    const VkInstanceCreateInfo *ci = pCreateInfo;
    VkInstanceCreateInfo filtered;
    char **names = NULL;

    if (pCreateInfo && pCreateInfo->enabledExtensionCount > 0 && dm_p_vkEnumerateInstanceExtensionProperties) {
        uint32_t avail_n = 0;
        dm_p_vkEnumerateInstanceExtensionProperties(NULL, &avail_n, NULL);
        VkExtensionProperties *avail = NULL;
        if (avail_n > 0) {
            avail = (VkExtensionProperties *)malloc(sizeof(VkExtensionProperties) * avail_n);
            if (avail) {
                if (dm_p_vkEnumerateInstanceExtensionProperties(NULL, &avail_n, avail) != VK_SUCCESS) avail_n = 0;
            }
        }
        fprintf(stderr, "[vk] 驱动报告的实例扩展共 %u 个\n", avail_n);
        for (uint32_t ai = 0; ai < avail_n && ai < 8; ai++)
            fprintf(stderr, "[vk]   实例扩展: %s\n", avail[ai].extensionName);
        if (avail && avail_n > 0) {
            uint32_t cnt = pCreateInfo->enabledExtensionCount;
            names = (char **)malloc(sizeof(char *) * (cnt ? cnt : 1));
            uint32_t kept = 0;
            for (uint32_t i = 0; i < cnt; i++) {
                const char *name = pCreateInfo->ppEnabledExtensionNames[i];
                int found = 0;
                for (uint32_t j = 0; j < avail_n; j++) {
                    if (strcmp(name, avail[j].extensionName) == 0) { found = 1; break; }
                }
                if (found) names[kept++] = (char *)name;
                else fprintf(stderr, "[vk] 驱动不支持该实例扩展，已剔除：%s\n", name);
            }
            filtered = *pCreateInfo;
            filtered.enabledExtensionCount = kept;
            filtered.ppEnabledExtensionNames = (const char *const *)names;
            ci = &filtered;
            fprintf(stderr, "[vk] 实例扩展：请求 %u 个，驱动支持 %u 个\n", cnt, kept);
        }
        free(avail);
    }

    VkResult r = dm_p_vkCreateInstance(ci, pAllocator, pInstance);
    free(names);
    if (r != VK_SUCCESS) fprintf(stderr, "[vk] vkCreateInstance 失败：%d\n", (int)r);
    if (r == VK_SUCCESS && pInstance && *pInstance) dm_vk_fill(*pInstance, NULL);
    return r;
}

/* ---- vkCreateDevice / vkDestroyDevice 包装：建完设备后重填 device 级函数 ---- */
VkResult dm_vk_CreateDevice(VkPhysicalDevice physicalDevice,
                             const VkDeviceCreateInfo *pCreateInfo,
                             const VkAllocationCallbacks *pAllocator, VkDevice *pDevice) {
    if (!dm_p_vkCreateDevice) return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r = dm_p_vkCreateDevice(physicalDevice, pCreateInfo, pAllocator, pDevice);
    if (r == VK_SUCCESS && pDevice && *pDevice) {
        if (!g_gdpa && g_gipa) g_gdpa = (PFN_vkGetDeviceProcAddr)g_gipa(NULL, "vkGetDeviceProcAddr");
        dm_vk_fill(NULL, *pDevice);
    }
    return r;
}

void dm_vk_DestroyDevice(VkDevice device, const VkAllocationCallbacks *pAllocator) {
    if (dm_p_vkDestroyDevice) dm_p_vkDestroyDevice(device, pAllocator);
}
