
/* 
*   Ref:
*   https://www.codeproject.com/Articles/2682/Serial-Communication-in-Windows
*   https://learn.microsoft.com/en-us/previous-versions/ff802693(v=msdn.10)?redirectedfrom=MSDN
*   https://www.kernel.org/doc/html/next/networking/device_drivers/can/can327.html
*   https://www.codeproject.com/Articles/2682/Serial-Communication-in-Windows
*   
*/

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

#define MAX_PATH_LENGTH 256u

/* ELM327 initialisation sequence.
 * The line length is limited by the buffer in can327_handle_prompt().
 */
static char *can327_init_script[] = {
	"AT WS\r",        /* v1.0: Warm Start */
	"AT PP FF OFF\r", /* v1.0: All Programmable Parameters Off */
	"AT M0\r",        /* v1.0: Memory Off */
	"AT AL\r",        /* v1.0: Allow Long messages */
	"AT BI\r",        /* v1.0: Bypass Initialisation */
	"AT CAF0\r",      /* v1.0: CAN Auto Formatting Off */
	"AT CFC0\r",      /* v1.0: CAN Flow Control Off */
	"AT CF 000\r",    /* v1.0: Reset CAN ID Filter */
	"AT CM 000\r",    /* v1.0: Reset CAN ID Mask */
	"AT E0\r",        /* v1.0: Echo On */
	"AT H0\r",        /* v1.0: Headers Off */
	"AT L0\r",        /* v1.0: Linefeeds Off */
	"AT SH 7DF\r",    /* v1.0: Set CAN sending ID to 0x7df */
	"AT ST FF\r",     /* v1.0: Set maximum Timeout for response after TX */
	"AT AT0\r",       /* v1.2: Adaptive Timing Off */
	"AT D1\r",        /* v1.3: Print DLC On */
	"AT S1\r",        /* v1.3: Spaces On */
	"AT TP B\r",      /* v1.0: Try Protocol B */
    "AT PP 0C SV 08\r",
    "AT PP 0C ON\r"
};

typedef struct elm327_commands_t_ {
    char *set_sending_id;
    char *set_receiving_id;
    char *reset;
    char *echo_on;
    char *echo_off;
    char *warm_start;
} Elm327Commands_t;

// See document ELM327_AT_Commands.pdf: https://drive.google.com/file/d/1o97tbYT3OM21B7AUXG8YYrgPdMqVMj8r/view?usp=drive_link
#define ELM327_COMMANDS_INIT { "ATSH001\r\0", "ATSR002\r\0", "ATZ\r\0", "ATE0\r\0", "ATE1\r\0", "AT WS\r\0" }

int elm327_init( void );
int elm327_deinit( void );
int elm327_read( void );
int elm327_write( char *at_command );

#define READ_BUFFER_SIZE        64u
#define READ_TIMEOUT            1000u            // milliseconds
#define SERIAL_PORT             "\\\\.\\COM6"   // Replace with the actual serial port on your system

const Elm327Commands_t elm = ELM327_COMMANDS_INIT;
static HANDLE serial_handle;
static boolean serial_error = FALSE;

int elm327_init( void ) 
{
    serial_handle = CreateFile(SERIAL_PORT, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, FILE_FLAG_OVERLAPPED, 0);
    if (serial_handle == INVALID_HANDLE_VALUE) {
        printf("Error opening serial port: %s\n", strerror(errno));
        return EXIT_FAILURE;
    }

    // Flush away any bytes previously read or written.
    BOOL success = FlushFileBuffers(serial_handle);
    if (!success)
    {
        printf("Failed to flush serial port: %s\n", strerror(errno));
        CloseHandle(serial_handle);
        return EXIT_FAILURE;
    }

    // Configure read and write operations to time out after 100 ms.
    COMMTIMEOUTS timeouts = {0};
    timeouts.ReadIntervalTimeout = 0;
    timeouts.ReadTotalTimeoutConstant = 100;
    timeouts.ReadTotalTimeoutMultiplier = 0;
    timeouts.WriteTotalTimeoutConstant = 100;
    timeouts.WriteTotalTimeoutMultiplier = 0;

    success = SetCommTimeouts(serial_handle, &timeouts);
    if (!success)
    {
        printf("Failed to set serial timeouts: %s\n", strerror(errno));
        CloseHandle(serial_handle);
        return EXIT_FAILURE;
    }

    DCB serial_params = { 0 };
    serial_params.DCBlength = sizeof(serial_params);

    // Set serial port options
    if (!GetCommState(serial_handle, &serial_params)) {
        printf("Error getting serial port state: %s\n", strerror(errno));
        CloseHandle(serial_handle);
        serial_error = TRUE;
        return EXIT_FAILURE;
    }

    serial_params.BaudRate = CBR_38400;
    serial_params.ByteSize = 8;
    serial_params.StopBits = ONESTOPBIT;
    serial_params.Parity = NOPARITY;

    if (!SetCommState(serial_handle, &serial_params)) {
        printf("Error setting serial port state: %s\n", strerror(errno));
        CloseHandle(serial_handle);
        serial_error = TRUE;
        return EXIT_FAILURE;
    }
    
    return EXIT_SUCCESS;
}

int elm327_deinit( void )
{
    elm327_write("ATE0\r");
    // elm327_read();
    if (serial_error)
    {
        DeleteFile(serial_handle);
    }

    // Close the serial port
    CloseHandle(serial_handle);

    return EXIT_SUCCESS;
}

int elm327_read( void )
{
    OVERLAPPED osReader = {0};
    boolean fWaitingOnRead = FALSE;
    char read_buffer[READ_BUFFER_SIZE] = { 0 };
    DWORD dwRead;
    DWORD dwRes;

    // Create the overlapped event. Must be closed before exiting
    // to avoid a handle leak.
    osReader.hEvent = CreateEvent(NULL, TRUE, FALSE, NULL);

    if (osReader.hEvent == NULL)
    {
        // Error creating overlapped event
        printf("Error reading on serial port: %ld\n", GetLastError());
    }
    
    if (!fWaitingOnRead) 
    {
        // Issue read operation.
        if (!ReadFile(serial_handle, read_buffer, READ_BUFFER_SIZE, &dwRead, &osReader)) 
        {
            if (GetLastError() != ERROR_IO_PENDING)     // read not delayed?
            {
                // Error in communications
                printf("Error reading on serial port: %ld\n", GetLastError());
                CloseHandle(osReader.hEvent);
                return EXIT_FAILURE;
            }
            else
            {
                fWaitingOnRead = TRUE;
            }
        }
        else 
        {    
            // read completed immediately
            read_buffer[dwRead] = '\0';
            printf("%s\n", read_buffer);
        }
    }
    if (fWaitingOnRead)
    {
        switch(WaitForSingleObject(osReader.hEvent, READ_TIMEOUT))
        {
            // Read completed.
            case WAIT_OBJECT_0:
                if (!GetOverlappedResult(serial_handle, &osReader, &dwRead, FALSE))
                {
                    // Error in communications
                    printf("Error reading on serial port: %ld\n", GetLastError());
                }
                else
                {
                    // Read completed successfully.
                    read_buffer[dwRead] = '\0';
                    printf("%s\n", read_buffer);
                }

                //  Reset flag so that another opertion can be issued.
                fWaitingOnRead = FALSE;
                break;

            case WAIT_TIMEOUT:
                // Operation isn't complete yet. fWaitingOnRead flag isn't
                // changed since I'll loop back around, and I don't want
                // to issue another read until the first one finishes.
                //
                // This is a good time to do some background work.
                printf("Read Timeout.\n");
                break;                       

            default:
                // Error in the WaitForSingleObject; abort.
                // This indicates a problem with the OVERLAPPED structure's
                // event handle.
                break;
        }
    }
    CloseHandle(osReader.hEvent);
    return EXIT_SUCCESS;
}

int elm327_write( char *at_command )
{
    OVERLAPPED osWrite = {0};
    const DWORD dwToWrite = strlen(at_command); 
    DWORD dwWritten;
    BOOL  fRes;

    // Create this write operation's OVERLAPPED structure hEvent.
    osWrite.hEvent = CreateEvent(NULL, TRUE, FALSE, NULL);
    if (osWrite.hEvent == NULL)
    {
        printf("Error creating overlapped event handle.\n");
        return EXIT_FAILURE;
    }

    // Issue write
    if (!WriteFile(serial_handle, at_command, dwToWrite, &dwWritten, &osWrite)) 
    {
        if (GetLastError() != ERROR_IO_PENDING)
        { 
            // WriteFile failed, but it isn't delayed. Report error.
            printf("Error writing to serial port: %ld\n", GetLastError());
            CloseHandle(osWrite.hEvent);
            return EXIT_FAILURE;
        }
        else
        {
            // Write is pending.
            switch(WaitForSingleObject(osWrite.hEvent, INFINITE))
            {
            // Overlapped event has been signaled.
            case WAIT_OBJECT_0:
                if (!GetOverlappedResult(serial_handle, &osWrite, &dwWritten, FALSE))
                {
                    fRes = FALSE;
                }    
                else 
                {
                    if (dwWritten != dwToWrite) 
                    {
                        // The write operation timed out. I now need to 
                        // decide if I want to abort or retry. If I retry, 
                        // I need to send only the bytes that weren't sent. 
                        // If I want to abort, I would just set fRes to 
                        // FALSE and return.
                        CloseHandle(osWrite.hEvent);
                        return EXIT_FAILURE;
                    }
                    else
                    {
                        // Write operation completed successfully.
                        fRes = TRUE;
                    }
                }
            break;

            default:
                // An error has occurred in WaitForSingleObject. This usually 
                // indicates a problem with the overlapped event handle.
                fRes = FALSE;
                break;
            }
        }
    }
    else 
    {
        // WriteFile completed immediately.
        if (dwWritten != dwToWrite) 
        {
            // The write operation timed out. I now need to 
            // decide if I want to abort or retry. If I retry, 
            // I need to send only the bytes that weren't sent. 
            // If I want to abort, then I would just set fRes to 
            // FALSE and return.
            fRes = FALSE;
        }
        else
        {
            fRes = TRUE;
        }
    }
    CloseHandle(osWrite.hEvent);
    return fRes;
}
