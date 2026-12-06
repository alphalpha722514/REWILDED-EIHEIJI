// CPU の奥行きバッファ。照明と投影は render.py、各画素は三角形の内部でだけ更新。
#include <stdint.h>
#include <math.h>
void raster(int w,int h,int count,const float *points,const int *indices,
            const uint8_t *colors,uint8_t *rgb,float *depth){
    for(int f=0; f<count; f++){
        const float *a=points+3*indices[3*f], *b=points+3*indices[3*f+1], *c=points+3*indices[3*f+2];
        float det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);
        if(fabsf(det)<1e-6f) continue;
        int x0=fmaxf(0,floorf(fminf(a[0],fminf(b[0],c[0]))));
        int x1=fminf(w-1,ceilf(fmaxf(a[0],fmaxf(b[0],c[0]))));
        int y0=fmaxf(0,floorf(fminf(a[1],fminf(b[1],c[1]))));
        int y1=fminf(h-1,ceilf(fmaxf(a[1],fmaxf(b[1],c[1]))));
        for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++){
            float dx=x+.5f-a[0], dy=y+.5f-a[1];
            float u=(dx*(c[1]-a[1])-dy*(c[0]-a[0]))/det;
            float v=((b[0]-a[0])*dy-(b[1]-a[1])*dx)/det;
            int pixel=y*w+x;
            float z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);
            if(u<0||v<0||u+v>1||z>=depth[pixel]) continue;
            depth[pixel]=z;
            for(int k=0;k<3;k++) rgb[3*pixel+k]=colors[3*f+k];
        }
    }
}
