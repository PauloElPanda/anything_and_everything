
// Idea of design pattern for State machine without the use of a swicth statement
// Snippet of main loop for µC

bool STOP = false;
int NR = 0;

void (*runFunc[])() = {
    send,                   // 0
    restartHoming,          // 1 
    magCheck,               // 2
    slot,                   // 3
    parkToMag,              // 4
    etc...                  // N
}

void loop()
{
    runFunc[NR]();
    if (STOP)
    {
        NR = 0;
    }
    else
    {
        NR++;
    }
}

