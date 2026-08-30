from enum import IntFlag


class Permission(IntFlag):
    NONE = 0x00
    READ = 0x01
    WRITE = 0x02
    DELETE = 0x04
    LIST = 0x08
    ADMIN = 0x10
    ALL = READ | WRITE | DELETE | LIST | ADMIN

    @classmethod
    def from_strings(cls, perms: list[str]) -> "Permission":
        res = cls.NONE
        mapping = {
            "read": cls.READ,
            "write": cls.WRITE,
            "delete": cls.DELETE,
            "list": cls.LIST,
            "admin": cls.ADMIN,
        }
        for p in perms:
            lowered = p.lower()
            if lowered in mapping:
                res |= mapping[lowered]
        return res

    def to_list(self) -> list[str]:
        res = []
        if self & Permission.READ:
            res.append("read")
        if self & Permission.WRITE:
            res.append("write")
        if self & Permission.DELETE:
            res.append("delete")
        if self & Permission.LIST:
            res.append("list")
        if self & Permission.ADMIN:
            res.append("admin")
        return res
