#include <stdio.h>
#include <stdlib.h>
#include "psych_zip.h"

/* Emit the CRC of the actual decompressed bytes, not the directory field. */
int main(int argc, char **argv) {
    if (psych_cmp("images/indicators.png","images/INDICATORS.png") ||
        psych_cmp("images/pause/pauseBar.png","images/pause/pausebar.png") ||
        psych_ncmp("Mods/Sonic/data","mods/sonic/",11) ||
        psych_cmp("a","AA")>=0 || psych_cmp("B","a")<=0 ||
        !psych_cmp("menu","menus")) return 4;
    mz_zip_archive z={0};
    char root[PSYCH_PATH], path[PSYCH_PATH];
    if (argc!=2 || !mz_zip_reader_init_file(&z,argv[1],0)) return 1;
    if (!psych_root(&z,root)) return 2;
    for (mz_uint i=0; i<mz_zip_reader_get_num_files(&z); ++i) {
        const char *p=psych_entry(&z,i,root,path);
        if (!p) continue;
        size_t size;
        void *data=mz_zip_reader_extract_to_heap(&z,i,&size,0);
        if (!data) { fprintf(stderr,"read error: %s\n",p); return 3; }
        printf("%08lx %zu %s\n",(unsigned long)mz_crc32(0,data,size),size,p);
        mz_free(data);
    }
    mz_zip_reader_end(&z);
    return 0;
}
