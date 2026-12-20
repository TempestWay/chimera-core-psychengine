/* Psych desktop release layout. Caller owns the open miniz archive.
   Preserve case, mount one unambiguous root, never launch the host EXE. */
#ifndef PSYCH_ZIP_H
#define PSYCH_ZIP_H
#include <string.h>
#include "miniz.h"

#define PSYCH_PATH 1100
/* Windows releases may refer to an asset with a different ASCII case.
   Use one locale-independent ordering for sorting, lookup and prefix scans. */
static int psych_ncmp(const char *a, const char *b, size_t n) {
    while (n--) {
        unsigned x=(unsigned char)*a++, y=(unsigned char)*b++;
        if (x>='A' && x<='Z') x+='a'-'A';
        if (y>='A' && y<='Z') y+='a'-'A';
        if (x!=y || !x) return (int)x-(int)y;
    }
    return 0;
}
static int psych_cmp(const char *a, const char *b) {
    return psych_ncmp(a,b,(size_t)-1);
}
static int psych_name(mz_zip_archive *z, mz_uint i, char *buf) {
    mz_uint size = mz_zip_reader_get_filename(z, i, buf, PSYCH_PATH);
    if (size < 2 || size > PSYCH_PATH || strlen(buf)+1 != size) return 0;
    for (char *p=buf; *p; p++) if (*p=='\\') *p='/';
    if (buf[0]=='/' || strchr(buf, ':') || strstr(buf,"//")) return 0;
    for (char *p=buf; p; ) {
        char *end=strchr(p,'/');
        size_t len=end ? (size_t)(end-p) : strlen(p);
        if (!len || (len==1 && *p=='.') || (len==2 && !memcmp(p,"..",2))) return 0;
        p=end ? end+1 : NULL;
    }
    return 1;
}

static int psych_root(mz_zip_archive *z, char *prefix) {
    static const char marker[]="assets/shared/data/introText.txt";
    int found=0;
    for (mz_uint i=0; i<mz_zip_reader_get_num_files(z); ++i) {
        char name[PSYCH_PATH];
        if (!psych_name(z,i,name)) continue;
        size_t len=strlen(name);
        if (len<sizeof(marker)-1) continue;
        size_t n=len-(sizeof(marker)-1);
        if ((n && name[n-1]!='/') || strcmp(name+n,marker)) continue;
        if (found) return 0;
        memcpy(prefix,name,n);
        prefix[n]=0;
        found=1;
    }
    return found;
}

static const char *psych_entry(mz_zip_archive *z, mz_uint i, const char *prefix, char *buf) {
    size_t n=strlen(prefix);
    if (!psych_name(z,i,buf) || strncmp(buf,prefix,n)) return NULL;
    const char *p=buf+n;
    if (!strncmp(p,"assets/",7) || !strncmp(p,"mods/",5) ||
        !strncmp(p,"manifest/",9) || !strcmp(p,"modsList.txt")) return p;
    return NULL;
}
#endif
