//in s.h:
typedef struct S_s S_t;

S_t *create_S(void);
void destroy_S(const S_t *s);
int get_S_a(const S_t *s);
void set_S_a(S_t *s, const int a);

//in s.c
#include "s.h"
struct S_s {
    const int _a;
};

S_t * create_S(void) {
    return calloc(1, sizeof(S_t));
}

void destroy_S(const S_t *s) {
    free((S_t *)s);
}

int get_S_a(const S_t *s) {
    return s->_a;
}

void set_S_a(S_t *s, const int a) {
    s->_a = a;
}

// In main.c
#include "s.h"
int main(void) {
    // const S_t s1; // Error: size of S_t unknown here
    S_t *s2 = create_S();
    // s2->_a = 8; // Error: members of S_t unknown here
    set_S_a(s2, 8); // OK

    printf("s2->a == %d\n", get_S_a(s2));

    destroy_S(s2);
}