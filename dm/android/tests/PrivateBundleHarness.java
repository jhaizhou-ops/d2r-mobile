// 从宿主测试驱动私人资源包暂存。 | Drive private bundle staging from host tests.
package com.xiaoboluo.d2r;

import java.io.File;
import java.io.IOException;

public final class PrivateBundleHarness {
    public static void main(String[] args) {
        try {
            System.out.println(PrivateBundle.prepare(new File(args[0]), new File(args[1]), args[2],
                percent -> { if (args.length > 3) System.err.println(percent); }).getAbsolutePath());
        } catch (IOException e) {
            e.printStackTrace();
            System.exit(1);
        }
    }
}
