from rest_framework import permissions


class IsOwnerOrCoHostOrReadOnly(permissions.BasePermission):
    """
    Custom permission to implement rental listing access control:
    - Owner: full access (read, update, delete, manage co-hosts)
    - Co-host: read and update only (cannot change co-hosts or delete)
    - Others: read-only access
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request (authenticated or not)
        if request.method in permissions.SAFE_METHODS:
            return True

        # Owner has full permissions
        if obj.owner == request.user:
            return True

        # Co-hosts can update but not delete
        if request.method in ['PUT', 'PATCH']:
            is_cohost = obj.co_hosts.filter(id=request.user.id).exists()
            if is_cohost:
                # Check if trying to modify co_hosts field
                if 'co_hosts' in request.data:
                    return False
                return True

        # Deny all other operations (DELETE, etc.) for co-hosts
        return False
