"""生成 dm_vk_dispatch.h —— 把引擎所有 vk* 调用重定向到可切换的函数表。
用法：python gen_vk_dispatch.py <vk_used.txt> <输出头文件>
"""
import sys, io, os

used = [l.strip() for l in io.open(sys.argv[1], encoding='utf-8') if l.strip()]
out = sys.argv[2]

# 这两个要包一层（device 创建后需要重填 device 级函数），不用宏
SPECIAL = {'vkCreateInstance', 'vkCreateDevice', 'vkDestroyDevice'}

normal = [f for f in used if f not in SPECIAL]
special = [f for f in used if f in SPECIAL]

L = []
L.append('/* dm_vk_dispatch.h —— 自动生成，请勿手改')
L.append(' *')
L.append(' * 作用：把引擎里所有 vk* 调用重定向到 dm_vk_icd.c 维护的函数表，')
L.append(' *       从而可以在「系统 Adreno 驱动」与「内置 Turnip 驱动」之间切换。')
L.append(' *')
L.append(' * 用法：编译时加 -include dm_vk_dispatch.h（强制预包含），源码零改动。')
L.append(' */')
L.append('#pragma once')
L.append('')
L.append('#ifndef VK_USE_PLATFORM_ANDROID_KHR')
L.append('#define VK_USE_PLATFORM_ANDROID_KHR 1')
L.append('#endif')
L.append('#include <vulkan/vulkan.h>')
L.append('')
L.append('#ifdef __cplusplus')
L.append('extern "C" {')
L.append('#endif')
L.append('')
L.append('/* ---- 函数表（由 dm_vk_icd.c 填写）---- */')
for f in normal:
    L.append(f'extern PFN_{f} dm_p_{f};')
for f in special:
    L.append(f'extern PFN_{f} dm_p_{f};')
L.append('')
L.append('/* ---- 表的装载与切换 ---- */')
L.append('/* 用系统 Vulkan loader（原厂驱动）。成功返回 0 */')
L.append('int dm_vk_dispatch_use_system(void);')
L.append('/* 直接加载一个 ICD/HAL 驱动 .so（内置 Turnip）。成功返回 0，失败返回负数 */')
L.append('int dm_vk_dispatch_load_icd(const char *path);')
L.append('/* 启动时装表：DM_VK_DRIVER 指定则用内置驱动，否则用系统。成功返回 0 */')
L.append('int dm_vk_dispatch_boot(void);')
L.append('/* 当前用的是不是内置驱动（1/0），以及驱动名（可能为 NULL） */')
L.append('int dm_vk_dispatch_is_custom(void);')
L.append('const char *dm_vk_dispatch_driver_name(void);')
L.append('')
L.append('/* vkCreateDevice / vkDestroyDevice 包一层：建完设备后重填 device 级函数。')
L.append(' * 注意：这两个声明必须在 extern "C" 块内，否则 C++ 编译单元会按 C++ 修饰名引用，')
L.append(' * 与 dm_vk_icd.c（C）里的定义对不上，链接时报 undefined symbol。 */')
L.append('VkResult dm_vk_CreateInstance(const VkInstanceCreateInfo *pCreateInfo,')
L.append('                            const VkAllocationCallbacks *pAllocator, VkInstance *pInstance);')
L.append('VkResult dm_vk_CreateDevice(VkPhysicalDevice physicalDevice,')
L.append('                             const VkDeviceCreateInfo *pCreateInfo,')
L.append('                             const VkAllocationCallbacks *pAllocator, VkDevice *pDevice);')
L.append('void dm_vk_DestroyDevice(VkDevice device, const VkAllocationCallbacks *pAllocator);')
L.append('')
L.append('#ifdef __cplusplus')
L.append('}')
L.append('#endif')
L.append('')
L.append('/* ---- 宏映射：之后所有 vk*() 调用都走我们的表 ---- */')
for f in normal:
    L.append(f'#define {f} dm_p_{f}')
L.append('')
L.append('#define vkCreateInstance dm_vk_CreateInstance')
L.append('#define vkCreateDevice dm_vk_CreateDevice')
L.append('#define vkDestroyDevice dm_vk_DestroyDevice')
L.append('')

io.open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
print(f'dm_vk_dispatch.h: {len(normal)} 个宏 + {len(special)} 个特殊（共 {len(used)}）')
