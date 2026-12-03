"""Store the Sub2API client key in Windows Credential Manager."""

class WindowsCredentialStore:
    GENERIC = 1
    PERSIST_LOCAL_MACHINE = 2
    ERROR_NOT_FOUND = 1168

    def __init__(self, target):
        self.target = target
        import ctypes
        from ctypes import wintypes

        class Credential(ctypes.Structure):
            _fields_ = [
                ("Flags", wintypes.DWORD),
                ("Type", wintypes.DWORD),
                ("TargetName", wintypes.LPWSTR),
                ("Comment", wintypes.LPWSTR),
                ("LastWritten", wintypes.FILETIME),
                ("CredentialBlobSize", wintypes.DWORD),
                ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                ("Persist", wintypes.DWORD),
                ("AttributeCount", wintypes.DWORD),
                ("Attributes", ctypes.c_void_p),
                ("TargetAlias", wintypes.LPWSTR),
                ("UserName", wintypes.LPWSTR),
            ]

        credential_pointer = ctypes.POINTER(Credential)
        api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
        api.CredReadW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(credential_pointer),
        ]
        api.CredReadW.restype = wintypes.BOOL
        api.CredWriteW.argtypes = [credential_pointer, wintypes.DWORD]
        api.CredWriteW.restype = wintypes.BOOL
        api.CredFree.argtypes = [ctypes.c_void_p]
        api.CredFree.restype = None
        self.api = api
        self.ctypes = ctypes
        self.credential = Credential
        self.credential_pointer = credential_pointer

    def read(self):
        pointer = self.credential_pointer()
        if not self.api.CredReadW(self.target, self.GENERIC, 0, self.ctypes.byref(pointer)):
            error = self.ctypes.get_last_error()
            if error == self.ERROR_NOT_FOUND:
                return ""
            raise self.ctypes.WinError(error)
        try:
            credential = pointer.contents
            if not credential.CredentialBlobSize:
                return ""
            blob = self.ctypes.string_at(credential.CredentialBlob, credential.CredentialBlobSize)
            return blob.decode("utf-8")
        finally:
            self.api.CredFree(pointer)

    def write(self, key):
        encoded = key.encode("utf-8")
        blob = (self.ctypes.c_ubyte * len(encoded)).from_buffer_copy(encoded)
        credential = self.credential(
            Type=self.GENERIC,
            TargetName=self.target,
            CredentialBlobSize=len(blob),
            CredentialBlob=blob,
            Persist=self.PERSIST_LOCAL_MACHINE,
        )
        try:
            if not self.api.CredWriteW(self.ctypes.byref(credential), 0):
                raise self.ctypes.WinError(self.ctypes.get_last_error())
        finally:
            self.ctypes.memset(blob, 0, len(blob))
